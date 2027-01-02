"""Reviewer's look at the tiny MuJoCo test, g6-offline-tools at a84df37e (2026-12-25). UNSCORED. Run with G6_TREE. MuJoCo and the planner are never loaded; the author's stand-in takes MuJoCo's place.
``OPEN``: passes while the gap exists."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

TREE = Path(os.environ["G6_TREE"])
for f in ("experiments/D49_g6_offline", "src"):
    sys.path.insert(0, str(TREE / f))

import g6_compiler_start as CS  # noqa: E402
import g6_mujoco_tiny as T  # noqa: E402
import test_d49_mujoco_tiny as TT  # noqa: E402
from test_d49_mujoco_tiny import go  # noqa: E402,F401

ROOT = ET.fromstring(T.XML)
DOC = Path(sys.prefix) / "lib/python3.12/site-packages/mujoco/doc/XMLschema.rst"


# ---- 2. will MuJoCo take the model? ------------------------------------------------------------------------------------------------------------------------------------
def schema() -> dict:
    """{path of an element: its attributes}, from the text that comes with the installed 4.0.1."""
    stack, tree = [], {}
    for line in DOC.read_text(encoding="utf-8").splitlines():
        deep = len(line) - len(line.lstrip())
        m = re.match(r"\s*\.\. dropdown:: (?::ref:`([\w ()]+)<[^>]+>`|(\S+))", line)
        if m:
            while stack and stack[-1][0] >= deep:
                stack.pop()
            stack.append((deep, (m.group(1) or m.group(2)).strip()))
            tree.setdefault(tuple(x[1] for x in stack), set())
        m = re.match(r"\s*:ref:`(\w+)<", line)
        if m and stack:
            tree[tuple(x[1] for x in stack)].add(m.group(1))
    return tree


def test_every_element_and_attribute_is_in_mujocos_own_schema():
    tree, bad, seen = schema(), [], 0
    assert len(tree) > 150

    def look(e, path):
        nonlocal seen
        p = []
        for x in ("(world)body" if y in ("worldbody", "body") else y for y in path):
            if not (x in ("(world)body", "default") and x in p):
                p.append(x)
        seen += 1
        if not any(q[-1] == p[-1] and (len(p) < 2 or p[-2] in q) and set(e.attrib) <= a for q, a in tree.items()):
            bad.append((path, sorted(e.attrib)))
        for k in e:
            look(k, [*path, k.tag])
    look(ROOT, ["mujoco"])
    assert bad == [] and seen > 40


def test_names_are_there_once_and_everything_named_exists():
    every = lambda *tags: [e for t in tags for e in ROOT.iter(t) if e.get("name")]  # noqa: E731
    wb = ROOT.find("worldbody")
    names = {"body": [e.get("name") for e in wb.iter("body")], "geom": [e.get("name") for e in wb.iter("geom")], "joint": [e.get("name") for e in wb.iter("joint")], "mesh": [e.get("name") for e in ROOT.find("asset").iter("mesh")],
             "tendon": [e.get("name") for e in ROOT.find("tendon")], "actuator": [e.get("name") for e in ROOT.find("actuator")], "material": [e.get("name") for e in every("material")]}
    assert all(None not in v and len(v) == len(set(v)) for v in names.values())
    for e in ROOT.iter():
        for k, kind in (("body1", "body"), ("body2", "body"), ("joint", "joint"), ("joint1", "joint"), ("joint2", "joint"), ("tendon", "tendon"), ("material", "material")):
            if e.get(k):
                assert e.get(k) in names[kind], (e.tag, k)
        if e.tag == "geom" and e.get("mesh"):
            assert e.get("mesh") in names["mesh"]
    for e in wb.iter("inertial"):
        a = sorted(map(float, e.get("diaginertia").split()))
        assert a[0] > 0 and a[0] + a[1] >= a[2] and float(e.get("mass")) > 0
    for e in ROOT.iter():                                                       # numbers of numbers, and ranges the right way round
        for k, n in (("pos", 3), ("axis", 3), ("anchor", 3), ("diaginertia", 3), ("friction", 3), ("rgba", 4), ("polycoef", 5), ("solref", 2), ("range", 2), ("ctrlrange", 2), ("forcerange", 2), ("biasprm", 3)):
            if e.get(k):
                v = [float(x) for x in e.get(k).split()]
                assert len(v) == n and (n != 2 or k == "solref" or v[0] < v[1]), (e.tag, k)
    key = ROOT.find("keyframe/key")
    assert len(key.get("qpos").split()) == len(names["joint"]) == 4 and len(key.get("ctrl").split()) == len(names["actuator"]) == 2


# ---- 4. do the pairs meet? Own calculation of the posture of ``question`` ----------------------------------------------------------------------------------------------------
def turn(axis, a):
    k, c, s = np.array(axis, float), np.cos(a), np.sin(a)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def shapes() -> dict:
    """{name: (kind, corners in the world)} for the bodies of both arms and the cube."""
    from scipy.spatial import ConvexHull  # noqa: F401
    ell, egg = (np.array(f()[0]) for f in (T.ell, T.egg))
    box = lambda h: np.array([(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)])  # noqa: E731
    disc = np.array([(0.015 * np.cos(t), 0.015 * np.sin(t), z) for t in np.linspace(0, 2 * np.pi, 24, endpoint=False) for z in (-0.005, 0.005)])
    out = {"cube": ("box", box(0.03) + [0.04, 0.0, 0.16])}
    for pre, p0, R0, q in (("", np.zeros(3), np.eye(3), (0.05, 0.02, 0.1, 0.1)), ("B_", np.array([0.08, 0, 0]), np.diag([-1.0, -1, 1]), (-0.05, 0.02, 0.1, 0.1))):
        put = lambda R, p, v: v @ R.T + p  # noqa: E731
        out[pre + "base_ell"] = ("mesh", put(R0, p0, ell))
        Rl, pl = R0 @ turn((0, 0, 1), q[0]), p0 + R0 @ [0, 0, 0.03]
        out[pre + "link_egg"] = ("mesh", put(Rl, pl, egg))
        Rh, ph = Rl @ turn((0, 1, 0), q[1]), pl + Rl @ [0.03, 0, 0.09]
        out[pre + "fingertip"] = ("box", put(Rh, ph, box(0.02)))
        for s, y, a in (("left", 0.012, q[2]), ("right", -0.012, q[3])):
            out[f"{pre}{s}_ell"] = ("mesh", put(Rh @ turn((1, 0, 0), a), ph + Rh @ [0, y, 0.03], ell))
        if pre:
            out["B_ft_disc"] = ("cylinder", put(Rl, pl + Rl @ [0.01, 0, 0.13], disc))
    return out


def deep(a, b) -> float:
    """Radius of the largest ball that lies in both convex shapes; negative or none: they do not meet."""
    from scipy.optimize import linprog
    from scipy.spatial import ConvexHull
    E = np.concatenate([ConvexHull(a).equations, ConvexHull(b).equations])
    r = linprog([0, 0, 0, -1], A_ub=np.c_[E[:, :3], np.ones(len(E))], b_ub=-E[:, 3], bounds=[(None, None)] * 4)
    return float(r.x[3]) if r.success else -1.0


def test_all_five_kinds_of_pairs_overlap_by_a_good_margin():
    s = shapes()
    met = {"box and box": deep(s["fingertip"][1], s["cube"][1]), "box and cylinder": deep(s["B_ft_disc"][1], s["cube"][1]), "box and mesh": deep(s["left_ell"][1], s["cube"][1]),
           "mesh and mesh": deep(s["base_ell"][1], s["link_egg"][1]), "mesh and plane": -float(s["link_egg"][1][:, 2].min())}
    print({k: round(1e3 * v, 1) for k, v in met.items()}, "mm")
    assert all(v > 0.001 for v in met.values()), met
    assert deep(s["link_egg"][1], s["B_link_egg"][1]) > 0.001                 # and one between the arms, where no rule about parent and child applies


# ---- 4. the outcomes --------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_OPEN_same_comes_out_although_nothing_met(go):  # noqa: F811
    code, r = go(more="def mj_collision(m, d):\n    TIMER[0]()\n    d.ncon, d.contact = 0, []\n")
    assert code == 0 and r["result"] == "SAME" and r["inside"]["pairs_that_met"] == []


def test_OPEN_the_code_of_a_look_without_run_is_that_of_SAME(capsys):
    assert T.main([]) == T.SAME == 0 and "nothing was started" in capsys.readouterr().out


def test_OPEN_a_warning_outside_is_not_kept(go):  # noqa: F811
    """MuJoCo writes warnings into MUJOCO_LOG.TXT. Outside that works and the file goes with the folder; inside it is the end. The result then names a call, and not that there was a warning."""
    code, r = go(more="_ff = MjSpec.from_file\ndef _warn(path):\n    fd = libc.open(b'MUJOCO_LOG.TXT', 0o2101, 0o600)\n    libc.write(fd, b'WARNING: words of MuJoCo\\n', 25)\n    return _ff(path)\nMjSpec.from_file = staticmethod(_warn)\n")
    assert code == 31 and re.search(r"call (2|257) \(open", r["inside"]["text"]) and "WARNING" not in json.dumps(r) and "MUJOCO_LOG" not in json.dumps(r)


@pytest.mark.parametrize("a, b", [({"x": 1.0}, {"x": 1.0 + 2 ** -52}), ({"x": [1, 2]}, {"x": [1]}), ({"x": "a"}, {"x": "b"}), ({"x": 1}, {}), ({"x": float("nan")}, {"x": float("nan")}), ({"x": {"y": 1}}, {"x": {"z": 1}}),
                                  ({"x": [["a", 0.1]]}, {"x": [["a", 0.1000001]]}), ({"x": -0.0}, {"x": None})])
def test_every_difference_counts(a, b):
    assert T.differences(a, b) and T.differences(b, a) and T.differences({"x": a.get("x") if a.get("x") == a.get("x") else 0}, {"x": a.get("x") if a.get("x") == a.get("x") else 0}) == {}


def test_a_difference_in_one_number_of_the_model_or_the_arm_is_seen(go):  # noqa: F811
    inside = "libc.access(b'/etc/passwd', 0) != 0"
    code, r = go(more=f"_j = mj_jacBody\ndef mj_jacBody(m, d, p, r, b):\n    _j(m, d, p, r, b)\n    if {inside}: p[0, 1] += 1e-15\n")
    assert code == 33 and set(r["inside"]["differs"]) == {"arm"}


def test_time_and_memory_end_it_too(go, monkeypatch):  # noqa: F811
    monkeypatch.setattr(T, "LIMITS", T.GU.Limits(4, 500))
    inside = "libc.access(b'/etc/passwd', 0) != 0"
    code, r = go(more=f"if {inside}:\n    while True: pass\n")
    assert code == 31 and r["inside"]["kind"] == "time" and r["inside"]["error_output"] == []       # no stage is named here, although the page promises it
    monkeypatch.setattr(T, "LIMITS", T.GU.Limits(30, 150))
    code, r = go(more=f"if {inside}:\n    KEEP = [bytes([1]) * (8 << 20) for _ in range(100)]\n")
    assert code == 31 and r["inside"]["kind"] in ("memory", "barrier")


# ---- 1 and 6. scope, names, paths ----------------------------------------------------------------------------------------------------------------------------------------------
def test_nothing_private_and_no_compiler_or_step_is_handed_in(tmp_path):
    files = T.lay_out(tmp_path, json.loads(CS.LIST.read_text(encoding="utf-8")))
    assert len(files) == len(T.FILES) + 4 and sum(n.startswith("tiny/") for n in files) == 3 and not [n for n in files if re.search(r"third_party|planner|D28|D22|D33|D18|D17|compiled|\.json", n)]
    text = (T.HERE / "g6_mujoco_tiny_inside.py").read_text() + (T.HERE / "g6_mujoco_tiny.py").read_text()
    code = re.sub(r'"""(?:.|\n)*?"""|#.*', "", text)
    assert not re.search(r"mj_step|mj_forward|Renderer|render\(|_cb\(|prepare_inside|compile_plan\b|third_party", code)


def test_words_with_paths_of_this_machine_do_not_reach_the_file(go):  # noqa: F811
    code, r = go(more="raise ValueError('/home/somebody/x.stl and /mnt/c/Users/somebody/y and ' + __file__)\n")
    kept = json.dumps(r)
    assert code == 34 and "somebody" not in kept and "/home/" not in kept and "/mnt/" not in kept and "/tmp/" not in kept
