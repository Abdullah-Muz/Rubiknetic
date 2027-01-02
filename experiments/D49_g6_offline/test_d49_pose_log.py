"""N2: the piece-pose log (``rubiknetic.g6.pose_log``) and the state recomputed from it (``g6_pose_rescore``).
MuJoCo is blocked; the cube, the data object and the tour are made up from the logical cube models. Nothing here shows
that a real tour stays bit-identical with the recorder: that needs one real run (pose_log.py, ASSUMPTION)."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "src")]
import g6_pose_rescore as PR  # noqa: E402

from rubiknetic.cube_logic import HOME_POSITIONS, SOLVED, GeometricCube, observe, parse, random_scramble  # noqa: E402
from rubiknetic.cube_logic.convert import geometric_to_cubie  # noqa: E402
from rubiknetic.g6 import seq_tour_adapter as STA  # noqa: E402
from rubiknetic.g6.pose_log import PREFIX, STATE_FIELDS, PoseRecorder, state_sha256  # noqa: E402
from scipy.spatial.transform import Rotation  # noqa: E402

PITCH = 0.019
NAMES = ["cubie_" + "".join({-1: "n", 0: "0", 1: "p"}[v] for v in h) for h in HOME_POSITIONS]


def rot(v):
    a = float(np.linalg.norm(v))
    if a == 0:
        return np.eye(3)
    x, y, z = np.asarray(v) / a
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


def label(c):
    return None if c is None else {k: list(getattr(c, k)) for k in ("cp", "co", "ep", "eo")}


class Readout:
    """Stand-in for CubeReadout: the same fields and the same frame arithmetic, no MuJoCo."""

    def __init__(self):
        self.core, self.pitch = 0, PITCH
        self.body_ids, self.geom_ids = np.arange(1, 27), np.arange(26) + 5
        ball = np.array([sum(map(abs, h)) >= 2 for h in HOME_POSITIONS])
        self.m = types.SimpleNamespace(geom_bodyid=np.r_[np.zeros(5, int), np.arange(1, 27)],
                                       body_jntadr=np.arange(27), body_jntnum=np.ones(27, int),
                                       jnt_type=np.r_[0, np.where(ball, 1, 3)], jnt_qposadr=np.r_[0, 7 + 4 * np.arange(26)],
                                       body=lambda i: types.SimpleNamespace(name=(["core"] + NAMES)[i]))

    def poses(self, d):
        rc = d.xmat[0].reshape(3, 3)
        return ((d.geom_xpos[self.geom_ids] - d.xpos[0]) @ rc / self.pitch,
                np.einsum("ji,njk->nik", rc, d.xmat[self.body_ids].reshape(-1, 3, 3)))

    def observe(self, d):
        return observe(*self.poses(d))


ORIGINAL = Readout.__dict__["observe"]


def data(g: GeometricCube, rng, t=0.0, noise_deg=1.5, layer=None):
    """World poses of a cube in state g under a random core pose, each piece tilted by a little; ``layer``: (face axis,
    degrees) turns one layer part of the way."""
    Rc, pc = rot(rng.normal(0, 2, 3)), rng.normal(0, 0.3, 3)
    d = types.SimpleNamespace(time=t, xpos=np.zeros((27, 3)), xmat=np.zeros((27, 9)), geom_xpos=np.zeros((31, 3)),
                              qpos=rng.normal(size=120), **{f: np.zeros(3) for f in STATE_FIELDS if f != "qpos"})
    d.xpos[:] = pc
    d.xmat[0] = Rc.ravel()
    for i in range(26):
        e = rot(np.radians(noise_deg) * rng.uniform(-1, 1, 3) / np.sqrt(3))
        if layer is not None and g.positions[i] @ np.array(layer[0]) == 1:
            e = rot(np.radians(layer[1]) * np.array(layer[0], float)) @ e
        R = Rc @ e @ g.rotations[i]
        d.xmat[i + 1] = R.ravel()
        x, y, z, w = Rotation.from_matrix(e @ g.rotations[i]).as_quat()
        d.qpos[7 + 4 * i:11 + 4 * i] = [w, x, y, z]
        d.geom_xpos[i + 5] = pc + R @ (np.array(HOME_POSITIONS[i]) * PITCH)
    for v in (d.xpos, d.xmat, d.geom_xpos, d.qpos):
        v.setflags(write=False)                                   # a write by the recorder would raise
    return d


def derive(d):
    ro = Readout()
    pos = d.geom_xpos[ro.geom_ids]
    return PR.derive_state(d.xpos[0], d.xmat[0].reshape(3, 3), pos, d.xmat[ro.body_ids].reshape(-1, 3, 3), NAMES, PITCH)


SEQ_TOUR = '''
import types
RUNNER_ENV = "E9_SCORED_G4_RESULTS"
SEEDS_OK = ((29875, 29899), (28100, 28199))
RETRY_MAX_TOUR = 3
TA = types.SimpleNamespace()
TOUR = None
def reset_phase(): pass
def simulation_started(): return False
def scored_tour(seed, hold, plan_path, fault=None, fault_op=None, scored_seeds=None):
    return TOUR(seed, hold, plan_path)
'''


def make_tour(moves, seed=1, lie=None, fail_at=None, slip=None):
    """The oracle readings of ``seq_tour.run`` in their order: constructor, t0, per turn before / after / roll-back, end.
    ``lie``: the oracle class returns the solved cube from this reading on; ``slip``: hidden move after that turn."""
    def tour(s, hold, plan):
        rng, ro, g, t, d = np.random.default_rng(seed), Readout(), GeometricCube(), 0.0, None
        rows, turns = [], {}

        def read(new=True):
            nonlocal t, d
            t += 1.0
            d = data(g, rng, t)
            o = ro.observe(d)
            rows.append([t] + [0.0] * 24 + list(d.xpos[0] * 1e3))
            if fail_at is not None and len(rows) == fail_at:
                raise ValueError("controller exception")
            return label(SOLVED if lie is not None and len(rows) >= lie else o.state)
        read()
        t0 = read()
        for i, mv in enumerate(moves):
            read()
            g = g.apply(mv)
            after = read()
            turns[f"t{i}"] = {"move": {"move": str(mv), "observed_state": after, "rollback_state_unchanged": after == read()}}
            if slip == i:
                g = g.apply(parse("R")[0])
        end = read()
        rec = {"seed": s, "hold": hold, "plan": plan, "fault": None, "void": False, "carry_logs": {},
               "aim": {f: {} for f in STA.AIM_FIELDS}, "turn_places": {},       # what the robot since round 4 writes, empty: the adapter asks for it since 079798a4
               "online_rules": {**{k: 0 for k in STA.D42_ONLINE_RULE_KEYS}, "A7d_fingers": True, "aim": "made up"}, "t0_observed_state": t0, "turn_logs": turns,
               "final_observed_state": end}
        return rec, {"trace": {"tr": np.array(rows), "phases": np.array(["t0"])}, "signals": {"x": np.arange(3.0)}}
    return tour


@pytest.fixture
def run(tmp_path, monkeypatch):
    (tmp_path / "seq_tour.py").write_text(SEQ_TOUR, encoding="utf-8")
    monkeypatch.setattr(sys, "path", list(sys.path))
    sys.modules.pop("seq_tour", None)

    def go(tour, pose_log=True):
        ex = STA.SeqTourG6Executor(tmp_path, pose_log=pose_log)
        st = ex._mod()
        st.TA.CubeReadout, st.TOUR = Readout, tour
        return ex.run_tour({"seed": 52000, "hold": "c1", "plan_path": "p.json"}, [52000])
    yield go
    sys.modules.pop("seq_tour", None)
    assert Readout.__dict__["observe"] is ORIGINAL                # always uninstalled


# ---- the state from the poses ------------------------------------------------------------------------------------
def test_derived_state_equals_the_cube_model_on_random_states():
    rng = np.random.default_rng(0)
    for i in range(120):
        g = GeometricCube().apply_all(random_scramble(1 + i % 25, 900000 + i))
        st, info = derive(data(g, rng, noise_deg=3.0))
        assert st == label(geometric_to_cubie(g)), info
        assert info["max_angle_deg"] <= 3.0 + 1e-9
    assert (PR.POS_TOL_PITCH, PR.ANGLE_TOL_DEG) == tuple(observe.__defaults__)


def test_a_partly_turned_layer_is_judged_as_the_oracle_judges_it():
    """Same tolerances, two separate implementations: both refuse the same readings and give the same state."""
    rng, g, seen = np.random.default_rng(1), GeometricCube().apply_all(random_scramble(20, 900500)), set()
    for deg in (0.0, 2.0, 4.0, 5.0, 6.5, 8.0, 10.0, 30.0, 45.0, 60.0, 84.5, 87.0, 90.0):
        d = data(g, rng, noise_deg=0.2, layer=((0, 0, 1), deg))
        o, (st, info) = Readout().observe(d), derive(d)
        assert st == label(o.state if o.valid else None), (deg, info, o.problems)
        seen.add(st is None)
    assert seen == {True, False}


def test_exchanged_pieces_and_a_twisted_corner_change_the_state():
    d = data(GeometricCube(), np.random.default_rng(2), noise_deg=0)
    ro = Readout()
    pos, R = d.geom_xpos[ro.geom_ids], d.xmat[ro.body_ids].reshape(-1, 3, 3)
    core = d.xpos[0], d.xmat[0].reshape(3, 3)
    assert PR.derive_state(*core, pos, R, NAMES, PITCH)[0] == PR.SOLVED
    swapped = list(NAMES)
    i, j = NAMES.index("cubie_ppp"), NAMES.index("cubie_nnn")
    swapped[i], swapped[j] = swapped[j], swapped[i]
    assert PR.derive_state(*core, pos, R, swapped, PITCH)[0] != PR.SOLVED
    Rt = R.copy()
    Rt[i] = core[1] @ rot(np.ones(3) / np.sqrt(3) * 2 * np.pi / 3) @ core[1].T @ R[i]
    st = PR.derive_state(*core, pos, Rt, NAMES, PITCH)[0]
    assert st["cp"] == list(range(8)) and sorted(st["co"])[-1] in (1, 2) and st["ep"] == list(range(12))


def test_solves_equals_the_cubie_model():
    for i in range(30):
        x = SOLVED.apply_all(random_scramble(20, 901000 + i))
        inv = SOLVED.apply_all([m for s in reversed(random_scramble(20, 901000 + i)) for m in [s] * 3])
        assert PR.solves(label(x), label(inv)) is (x.multiply(inv) == SOLVED) is True
        assert not PR.solves(label(x), label(x)) or x.multiply(x) == SOLVED


# ---- the recorder in the adapter ---------------------------------------------------------------------------------
MOVES = parse("R U2 F' L D B2")


def test_tour_result_is_unchanged_and_the_log_agrees(run):
    r0, a0 = run(make_tour(MOVES), pose_log=False)
    r1, a1 = run(make_tour(MOVES))
    assert json.dumps(r0) == json.dumps(r1)                       # record untouched, key order included
    assert set(a1["trace"]) - set(a0["trace"]) == {PREFIX + k for k in PR.KEYS}
    for f in ("trace", "signals"):
        for k in a0[f]:
            assert a0[f][k].tobytes() == a1[f][k].tobytes()
    v = PR.check_record(r1, a1["trace"])
    assert v["status"] == "AGREES", v
    assert v["n_readings"] == 3 + 3 * len(MOVES) and v["final_state"] == label(SOLVED.apply_all(MOVES))
    assert PR.check_record(r0, a0["trace"])["status"] == "ABSENT"
    size = sum(a1["trace"][PREFIX + k].nbytes for k in PR.KEYS)
    assert size < 4000 * v["n_readings"] + 4000                    # bytes: about 3.6 kB per reading at 120 qpos values


def test_a_wrong_oracle_label_is_found(run):
    r, a = run(make_tour(MOVES, lie=3 + 3 * len(MOVES)))           # only the end label is wrong ("solved")
    v = PR.check_record(r, a["trace"])
    assert r["final_observed_state"] == PR.SOLVED
    assert v["status"] == "DIFFERS" and [p for p in v["problems"] if p.startswith("end:")]


def test_a_hidden_change_between_turns_is_found(run):
    r, a = run(make_tour(MOVES, slip=2))
    assert any("changed between two turns" in p for p in PR.check_record(r, a["trace"])["problems"])
    r, a = run(make_tour(MOVES, slip=len(MOVES) - 1))
    assert "the cube changed after the last turn" in PR.check_record(r, a["trace"])["problems"]


@pytest.mark.parametrize("change,needle", [
    (lambda a: a.pop(PREFIX + "names"), "lacks"),
    (lambda a: a.update({PREFIX + "t": a[PREFIX + "t"][::-1]}), "backwards"),
    (lambda a: a.update({PREFIX + "errors": np.array(["reading 3: X"])}), "recorder error"),
    (lambda a: a.update({PREFIX + k: a[PREFIX + k][:-2] for k in ("t", "core_p", "core_R", "piece_p", "piece_R", "state_sha256")}), "readings for"),
    (lambda a: a.update({"tr": a["tr"][:, :27]}), "28 columns"),
    (lambda a: a.update({"tr": a["tr"] + np.eye(1, 28) * 99}), "within 5 ms"),
    (lambda a: a.update({PREFIX + "core_name": np.array("cubie_0pp")}), "reference body"),
    (lambda a: a.update({PREFIX + "ball_adr": a[PREFIX + "ball_adr"] * 0 - 1}), "ball joints"),
    (lambda a: a.update({PREFIX + "piece_R": a[PREFIX + "piece_R"] * np.nan}), "not finite"),
])
def test_an_incomplete_log_is_never_agreement(run, change, needle):
    r, a = run(make_tour(MOVES))
    tr = dict(a["trace"])
    change(tr)
    v = PR.check_record(r, tr)
    assert v["status"] == "NOT_CHECKABLE" and needle in " ".join(v["problems"])


def test_the_log_of_another_tour_is_found(run):
    r, a = run(make_tour(MOVES))
    _, b = run(make_tour(MOVES, seed=2))
    mixed = {**a["trace"], **{k: v for k, v in b["trace"].items() if k.startswith(PREFIX)}}
    assert any("not from this tour" in p for p in PR.check_record(r, mixed)["problems"])


def test_poses_that_do_not_belong_to_the_state_are_found(run):
    r, a = run(make_tour(MOVES))
    v = PR.check_record(r, a["trace"])
    assert v["max_qpos_deg"] < 1e-4 and v["n_trace_comparisons"] == v["n_readings"] - 1
    q = a["trace"][PREFIX + "qpos"].copy()
    q[5] = q[4]                                                    # stale: the reading after the first turn
    v = PR.check_record(r, {**a["trace"], PREFIX + "qpos": q})
    assert v["status"] == "DIFFERS" and any("poses and qpos differ" in p for p in v["problems"])


def test_an_error_in_the_copy_never_reaches_the_tour(run, monkeypatch):
    r0, _ = run(make_tour(MOVES), pose_log=False)
    calls = {"n": 0}
    real = PoseRecorder._copy

    def bad(self, ro, d):
        calls["n"] += 1
        if calls["n"] == 4:
            raise RuntimeError("copy failed")
        real(self, ro, d)
    monkeypatch.setattr(PoseRecorder, "_copy", bad)
    r, a = run(make_tour(MOVES))
    assert json.dumps(r) == json.dumps(r0)
    assert PR.check_record(r, a["trace"])["status"] == "NOT_CHECKABLE"


def test_uninstalled_after_an_exception_and_never_installed_twice(run):
    with pytest.raises(ValueError, match="controller exception"):
        run(make_tour(MOVES, fail_at=5))
    assert Readout.__dict__["observe"] is ORIGINAL
    a, b = PoseRecorder(), PoseRecorder()
    a.install(Readout)
    try:
        with pytest.raises(RuntimeError, match="another pose recorder"):
            b.install(Readout)
    finally:
        a.uninstall()


def test_no_readout_class_is_a_load_error(tmp_path, run):
    ex = STA.SeqTourG6Executor(tmp_path, pose_log=True)
    ex._mod().TA.__dict__.pop("CubeReadout", None)
    with pytest.raises(STA.InterfaceError, match="CubeReadout"):
        ex.run_tour({"seed": 52000, "hold": "c1", "plan_path": "p.json"}, [52000])


def test_check_run_reads_a_folder_and_the_hash(tmp_path, run, capsys):
    import hashlib
    r, a = run(make_tour(MOVES))
    d = tmp_path / "out" / "G6"
    d.mkdir(parents=True)
    np.savez_compressed(d / "x1.trace.npz", **a["trace"])
    h = hashlib.sha256((d / "x1.trace.npz").read_bytes()).hexdigest()
    rec = {**r, "array_files": {"trace": {"file": "x1.trace.npz", "sha256": h}}}
    (d / "x1.json").write_text(json.dumps(rec), encoding="utf-8")
    assert PR.main(["--out", str(tmp_path / "out")]) == 0
    rec["array_files"]["trace"]["sha256"] = "0" * 64
    (d / "x1.json").write_text(json.dumps(rec), encoding="utf-8")
    assert PR.main(["--out", str(tmp_path / "out")]) == 4


# ---- the rule in both scorers, and the two comparisons of runs (D1, D5) ------------------------------------------------
def folder(root, r, a):
    import hashlib
    d = root / "G6"
    d.mkdir(parents=True)
    files = {}
    for n in ("trace", "signals"):
        np.savez_compressed(d / f"x1.{n}.npz", **a[n])
        files[n] = {"file": f"x1.{n}.npz", "sha256": hashlib.sha256((d / f"x1.{n}.npz").read_bytes()).hexdigest()}
    (d / "x1.json").write_text(json.dumps({**r, "array_files": files}), encoding="utf-8")
    return root


ON, OFF = {"config": {"pose_log": True}}, {"config": {}}


def test_a_missing_or_incomplete_log_is_not_solved_only_where_the_list_asks_for_it(tmp_path, run):
    r0, a0 = run(make_tour(MOVES), pose_log=False)
    r1, a1 = run(make_tour(MOVES))
    cut = {**a1, "trace": {**a1["trace"], PREFIX + "errors": np.array(["reading 3: X"])}}
    lie, al = run(make_tour(MOVES, lie=3 + 3 * len(MOVES)))
    good = folder(tmp_path / "good", r1, a1)
    assert PR.run_failures(good, ON) == {} == PR.run_failures(folder(tmp_path / "absent", r0, a0), OFF)
    for name, r, a, word in (("absent2", r0, a0, "ABSENT"), ("cut", r1, cut, "NOT_CHECKABLE"), ("lie", lie, al, "DIFFERS")):
        bad = PR.run_failures(folder(tmp_path / name, r, a), ON)
        assert list(bad) == [("G6", "x1")] and bad[("G6", "x1")].startswith(f"pose log {word}: ")
        res = {"pass": True, "failures": [], "reason_g4_table": None}
        v = PR.with_pose(res, bad[("G6", "x1")])
        assert v["pass"] is False and v["reason_g4_table"] == "OTHER" and res["pass"] is True
        assert v["failures"][0].startswith(f"[{PR.FAILURE_ID}] ")
    assert PR.with_pose(res, None) is res
    (good / "G6" / "x1.json").write_text("{", encoding="utf-8")
    assert "NOT_CHECKABLE" in PR.run_failures(good, ON)[("G6", "x1")]


def test_a_recording_that_was_written_damaged_is_not_solved_and_never_ends_the_verdict(tmp_path, run):
    """The record names the damaged file with its true SHA-256, so the file is opened. Until 2027-01-01 five of these six kinds of damage ended the verdict with an error."""
    import hashlib
    from test_d49_camera_run import DAMAGE, damaged
    r, a = run(make_tour(MOVES))
    for how in DAMAGE:
        d = folder(tmp_path / how, r, a) / "G6"
        f, rec = d / "x1.trace.npz", json.loads((d / "x1.json").read_text(encoding="utf-8"))
        f.write_bytes(damaged(f.read_bytes(), how))
        rec["array_files"]["trace"]["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
        (d / "x1.json").write_text(json.dumps(rec), encoding="utf-8")
        assert PR.run_failures(d.parent, ON)[("G6", "x1")].startswith("pose log NOT_CHECKABLE: malformed log or record"), how


def test_both_scorers_apply_the_same_failure_id():
    import g6_rescore as RS
    s = {"pass_in_scope": True, "failures": [], "failure_ids": [], "colour_solved": True}
    t = RS._with_pose(s, "pose log ABSENT: no log stored")
    assert t["pass_in_scope"] is False and t["failure_ids"] == [PR.FAILURE_ID] and PR.FAILURE_ID in RS.RESCORE_SCOPE
    assert RS._with_pose(s, None) is s
    src = {f: (HERE / f).read_text(encoding="utf-8") for f in ("g6_exec.py", "g6_combined.py", "g6_rescore.py")}
    assert "PR.with_pose(V.evaluate_solve(recs[k], t), pose.get(k))" in src["g6_exec.py"]
    assert "RS.rescore(out, reg, run_stopped=run_stopped, pose=pose, registry=preg, plan_root=root)" in src["g6_combined.py"]
    assert "_with_pose(score_record(recs[k], byk[k]), (pose or {}).get(k))" in src["g6_rescore.py"]


def test_the_rerun_comparison_works_with_the_log_on_and_voids_a_run_without_it(tmp_path, run):
    """D1: g6_rerun compares every array. Both runs with the log: equal. One without: different, so the R10 re-run keeps
    the log on and the neutrality check is a separate comparison."""
    import g6_rerun as RR
    one, two = run(make_tour(MOVES)), run(make_tour(MOVES))
    off = run(make_tour(MOVES), pose_log=False)
    f = {n: folder(tmp_path / n, *x) for n, x in (("one", one), ("two", two), ("off", off))}

    def data(n, name="trace"):
        return (f[n] / "G6" / f"x1.{name}.npz").read_bytes()
    assert RR.array_diffs(data("one"), data("two"), "x1") == []
    assert sum("only in" in x for x in RR.array_diffs(data("one"), data("off"), "x1")) == len(PR.KEYS)
    assert PR.neutral(f["one"], f["off"])["identical"] is True
    assert PR.main(["--out", str(f["one"]), "--neutral", str(f["off"])]) == 0
    assert PR.neutral(f["one"], f["two"])["identical"] is False       # both have the log: not the comparison meant
    other = folder(tmp_path / "other", *run(make_tour(MOVES, seed=5), pose_log=False))
    assert PR.neutral(f["one"], other)["tours"]["G6/x1"] == ["trace: tr differs"]


def test_equal_digests_mean_the_same_state():
    a, b = (data(GeometricCube(), np.random.default_rng(3), 1.0) for _ in range(2))
    assert state_sha256(a) == state_sha256(b)
    b.time = 1.0005
    assert state_sha256(a) != state_sha256(b)
    c = data(GeometricCube(), np.random.default_rng(3), 1.0)
    c.qvel = np.array([0.0, 0.0, 1e-300])
    assert state_sha256(a) != state_sha256(c)


# ---- static ------------------------------------------------------------------------------------------------------
def _imports(p: Path) -> set:
    return {(n.module or "").split(".")[0] if isinstance(n, ast.ImportFrom) else x.name.split(".")[0]
            for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))) if isinstance(n, (ast.Import, ast.ImportFrom))
            for x in n.names}


def test_imports():
    assert _imports(HERE / "g6_pose_rescore.py") <= set(sys.stdlib_module_names) | {"numpy"}
    assert _imports(REPO / "src/rubiknetic/g6/pose_log.py") == {"__future__", "hashlib", "numpy"}


def test_the_frozen_executor_reads_the_cube_where_the_scorer_expects_it():
    """Text of the frozen files: if a reading is added or removed, the count 3 + 3 per turn must be reviewed."""
    n = {f: len(re.findall(r"\bro\.observe\(", (REPO / f).read_text(encoding="utf-8").split(stop)[0])) for f, stop in (
        ("experiments/D28_g4_planner/seq_tour.py", "\x00"),                  # void start, t0, before a turn, end
        ("experiments/G3_env/residual/residual_arm.py", "\x00"),             # constructor
        ("experiments/D18_two_arm_m7/two_arm.py", "\ndef run("))}            # after the turn, after the roll-back
    assert list(n.values()) == [4, 1, 2]


def test_the_real_start_path_switches_the_log_on():
    t = (REPO / "experiments/D53_g6_s1_tools/real_start.py").read_text(encoding="utf-8")
    assert t.index("        pose_log_setting(doc)\n") > t.index("gate_problems(enabled=enabled") and "seeds_ok=GX.SEEDS_OK_COPY, pose_log=pose_log)" in t
    ns = {"Refusal": RuntimeError}
    fn = next(n for n in ast.parse(t).body if isinstance(n, ast.FunctionDef) and n.name == "pose_log_setting")
    exec(compile(ast.Module([fn], []), "real_start", "exec"), ns)      # noqa: S102  (the function alone, no import)
    ask = ns["pose_log_setting"]
    assert ask({"mode": "scored", "config": {"pose_log": True}}) is True
    assert ask({"mode": "smoke", "config": {"pose_log": False}}) is False
    for doc in ({"mode": "scored", "config": {"pose_log": False}}, {"mode": "smoke", "config": {}}, {"mode": "scored"}):
        with pytest.raises(RuntimeError, match="pose_log"):
            ask(doc)
