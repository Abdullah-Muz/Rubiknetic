"""Tests of x_t18_variants.py (D51 review checks X6, X4) without MuJoCo or any replay: the import guard, the edit math
(squaring, perturbation), the pre-stated verdicts, the output-path rule, the preflight refusals and the analysis on
synthetic outputs. Nothing is simulated. Run (WSL):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/test_x_t18_variants.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
RCA = HERE.parents[1]
os.environ["D51_X_DIAGNOSTIC_IMPORT_OK"] = "1"
sys.path.insert(0, str(HERE))
import x_t18_variants as X  # noqa: E402


def rand_rot(rng):
    return X.expm_rotvec(rng.normal(size=3) * 1.5)


def test_import_refused_without_flag():
    env = {k: v for k, v in os.environ.items() if k != "D51_X_DIAGNOSTIC_IMPORT_OK"}
    r = subprocess.run([sys.executable, "-B", "-c", "import x_t18_variants"], cwd=HERE, env=env,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode != 0 and "DIAGNOSTIC ONLY" in r.stderr


def test_quat_roundtrip_and_rotvec():
    rng = np.random.default_rng(1)
    for _ in range(200):
        R = rand_rot(rng)
        assert np.allclose(X.quat_to_mat(X.mat_to_quat(R)), R, atol=1e-12)
        assert np.allclose(X.expm_rotvec(X.rotvec(R)), R, atol=1e-9)
    Rpi = X.expm_rotvec(np.array([0.0, 0.0, np.pi]))
    assert np.isclose(np.linalg.norm(X.rotvec(Rpi)), np.pi)


def test_lattice_residual_recovers_small_offset():
    rng = np.random.default_rng(2)
    for _ in range(100):
        M = X.PERMS[rng.integers(24)]
        w0 = np.radians(rng.uniform(-3, 3, size=3))
        w, Mb = X.lattice_residual(X.expm_rotvec(w0) @ M)
        assert np.allclose(w, w0, atol=1e-12) and np.array_equal(Mb, M)


def test_squared_core_squares_in_A_frame_and_keeps_world_angvel():
    rng = np.random.default_rng(3)
    for _ in range(100):
        RA = rand_rot(rng)
        w0 = np.radians([0.3, -0.4, 1.55])                     # t18-like offset (deg) in A's axes
        Rc = RA @ X.expm_rotvec(w0) @ X.PERMS[rng.integers(24)]
        av = rng.normal(size=3)
        q_new, av_new, log = X.squared_core(X.mat_to_quat(Rc), av, RA)
        w1, _ = X.lattice_residual(RA.T @ X.quat_to_mat(q_new))
        assert np.linalg.norm(np.degrees(w1)) < 1e-9
        assert np.allclose(log["residual_before_deg"], np.degrees(w0), atol=1e-9)
        assert np.allclose(X.quat_to_mat(q_new) @ av_new, Rc @ av, atol=1e-12)    # world angular velocity kept
        assert np.isclose(np.linalg.norm(log["edit_rotation_world_deg"]), np.linalg.norm(np.degrees(w0)))


def test_perturbation_is_1e9_m_along_one_axis():
    p = np.array([0.1, 0.2, 0.3])
    for v, k in (("x6_px", 0), ("x6_py", 1), ("x6_pz", 2)):
        q = X.perturbed_pos(p, v)
        d = q - p
        assert np.isclose(d[k], 1e-9, rtol=1e-6) and np.count_nonzero(d) == 1
    assert np.array_equal(p, [0.1, 0.2, 0.3])                  # input untouched
    assert X.VARIANTS == {"x6": ["x6_px", "x6_py", "x6_pz"], "x4": ["x4_sq"], "c5": ["c5_sq"], "c5b": ["c5b_sq"]}
    assert X.TARGET == {"x6": ("s28151", "t18"), "x4": ("s28151", "t18"), "c5": ("s28154", "t4"),
                        "c5b": ("s28157", "t8")}


def test_turn_rotation_A_is_move_metric():
    rng = np.random.default_rng(4)
    RA0, RA1 = rand_rot(rng), rand_rot(rng)
    Rc0 = RA0 @ X.expm_rotvec(np.radians([0.1, 0.2, 1.5]))
    wt = np.radians([0.0, -1.24, -1.81])
    Rc1 = RA1 @ X.expm_rotvec(wt) @ RA0.T @ Rc0
    w = X.turn_rotation_A(RA0, Rc0, RA1, Rc1)
    assert np.allclose(w, np.degrees(wt), atol=1e-9)
    assert np.isclose(np.linalg.norm(w), 2.194, atol=1e-3)


@pytest.mark.parametrize("rots,verdict", [([2.19, 2.20, 2.25], "stable"), ([2.1, 2.2, 2.2], "between"),
                                          ([2.0, 2.3, 2.1], "between"), ([1.9, 2.21, 2.0], "Hns: unstable")])
def test_x6_verdict_prestated(rots, verdict):
    assert X.x6_verdict(rots)["verdict"] == verdict


@pytest.mark.parametrize("rot,w,verdict", [
    (0.5, [0.1, 0.2, 0.4], "H1 (cause 1): offset re-seat explains t18"),
    (1.3, [0.1, 1.25, 0.3], "Hmc (cause 5): move-type rotation about A's pad normal"),
    (1.3, [0.1, 0.8, 1.0], "neither as stated"),                # not mostly about the pad normal
    (0.9, [0.0, 0.9, 0.0], "neither as stated"),
    (1.5, [0.0, 1.5, 0.0], "neither as stated")])
def test_x4_verdict_prestated(rot, w, verdict):
    assert X.x4_verdict(rot, w)["verdict"] == verdict


@pytest.mark.parametrize("rot,verdict", [(0.5, "cause 1"), (0.51, "mixed"), (0.99, "mixed"), (1.0, "cause 5"),
                                         (1.48, "cause 5")])
def test_c5_verdict_prestated(rot, verdict):
    assert X.c5_verdict(rot, [0.1, rot, 0.1])["verdict"].startswith(verdict)


def test_set_target():
    X.set_target("c5")
    assert (X.TID, X.FORK_PHASE, X.STOP_PHASE_END) == ("s28154", "TA_t4", "TURN_t4")
    X.set_target("c5b")
    assert (X.TID, X.FORK_PHASE, X.STOP_PHASE_END) == ("s28157", "TA_t8", "TURN_t8")
    X.set_target("x4")
    assert (X.TID, X.FORK_PHASE, X.STOP_PHASE_END) == ("s28151", "TA_t18", "TURN_t18")


def test_out_allowed_only_under_out():
    assert X.out_allowed(HERE / "out" / "X6") and X.out_allowed(HERE / "out" / "X4")
    assert not X.out_allowed(HERE / "tables")
    assert not X.out_allowed(Path("/tmp/x"))
    assert not X.out_allowed(HERE / "out" / "pilot_r2" / "x")


def test_preflight_refuses_missing_model_and_bad_out(tmp_path):
    code = tmp_path / "code"
    (code / "experiments" / "D41_rca_replay").mkdir(parents=True)
    (code / "experiments" / "D41_rca_replay" / "replay.py").write_text("#\n")
    (code / ".git").write_text("gitdir: C:/dev/Rubiknetic/.git/worktrees/x\n")
    rec = tmp_path / "rec"
    rec.mkdir()
    (rec / "s28151.json").write_text("{}")
    man = tmp_path / "MANIFEST.json"
    man.write_text("{}")
    why = X.preflight(code, rec, man, HERE / "out" / "X6")
    assert len(why) == 2 and X.MODEL_REL in why[0] and X.TABLE_REL in why[1]
    model = code / X.MODEL_REL
    model.parent.mkdir(parents=True)
    model.write_text("<mujoco/>")
    why = X.preflight(code, rec, man, HERE / "out" / "X6")
    assert len(why) == 1 and X.TABLE_REL in why[0]             # the git-ignored magnet table (added 2026-12-20)
    (code / X.TABLE_REL).parent.mkdir(parents=True)
    (code / X.TABLE_REL).write_bytes(b"npz")
    assert X.preflight(code, rec, man, HERE / "out" / "X6") == []
    assert "not under" in X.preflight(code, rec, man, tmp_path / "o")[0]


def test_no_scored_path_references_the_script():
    for sub in ("src", "experiments/E9_scored_g4", "tests"):
        root = RCA / sub
        if not root.exists():
            continue
        for p in root.rglob("*.py"):
            assert "x_t18_variants" not in p.read_text(encoding="utf-8", errors="replace"), p


# ---- analysis on synthetic outputs ------------------------------------------------------------------------------------
def _write_role(folder, role, core_rot, turn_w_deg, r0_deg=(0.0, 0.0, 0.0), edit=None, prefix_ok=True, bi_ok=True,
                drift=1.0, viol=()):
    f = folder / role
    f.mkdir(parents=True)
    RA0 = np.eye(3)
    Rc0 = X.expm_rotvec(np.radians(r0_deg))
    Rc1 = X.expm_rotvec(np.radians(turn_w_deg)) @ Rc0
    n = 4
    baseA = np.tile(RA0.ravel(), (n, 1))
    core = np.stack([Rc0.ravel(), Rc0.ravel(), Rc1.ravel(), Rc1.ravel()])
    phase = np.array([[0], [0], [1], [1]], float)
    np.savez_compressed(f / "rows.npz", phase_names=np.array(["TA_t18", "TURN_t18"]), phase=phase,
                        baseA_R=baseA, core_R=core)
    S = {"role": role, "exception": None, "stop": "end", "numerical_failures": [], "edit": edit,
         "moves_after_fork": [{"t_end": 539.1, "move": {"core_rot_deg": core_rot, "nontarget_drift_deg": drift}}],
         "audited_sim_violations": list(viol), "modules": {"differs": []},
         "prefix_bit_identity": {"trace_identical": prefix_ok, "signals_identical": True}}
    if role == "control":
        S["bit_identity"] = {"trace_identical": bi_ok, "signals_identical": True}
    (f / "summary.json").write_text(json.dumps(S))


@pytest.fixture
def rec(tmp_path, monkeypatch):
    r = tmp_path / "results"
    (r / "PR2").mkdir(parents=True)
    (r / "PR2" / "s28151.json").write_text(json.dumps({"turn_logs": {"t18": {"move": {"core_rot_deg": 2.195}}}}))
    (r / "PR2" / "s28154.json").write_text(json.dumps({"turn_logs": {"t4": {"move": {"core_rot_deg": 1.4812}}}}))
    (r / "PR2" / "s28157.json").write_text(json.dumps({"turn_logs": {"t8": {"move": {"core_rot_deg": 2.262743}}}}))
    monkeypatch.setattr(X, "PR2_RESULTS", r)
    return r


def _analyse(folder, variant):
    X.analyse(types.SimpleNamespace(folder=str(folder), variant=variant))
    return json.loads((folder / f"{variant}_checks.json").read_text())


def _control(folder, **kw):
    _write_role(folder, "control", 2.195, [0.0, -1.24, -1.81], **kw)


def test_analyse_x6_stable_and_void(tmp_path, rec):
    f = tmp_path / "X6"
    _control(f)
    dis = X.DISCLOSURE.format(v="x6") + " [edit]"
    for v, rot in (("x6_px", 2.19), ("x6_py", 2.21), ("x6_pz", 2.20)):
        _write_role(f, v, rot, [0.0, -1.24, -1.81], edit={"residual_after_edit_deg": [0, 0, 0]}, viol=[dis])
    res = _analyse(f, "x6")
    assert res["V1p"] and res["V1c"] and res["outcome"] == "stable" and res["DIAGNOSTIC_STATE_EDIT"]
    assert all(r["Vm_ok"] for r in res["runs"].values())
    f2 = tmp_path / "X6b"
    _control(f2, prefix_ok=False)
    assert _analyse(f2, "x6")["outcome"].startswith("VOID")


def test_analyse_x6_undisclosed_violation_undecidable(tmp_path, rec):
    f = tmp_path / "X6"
    _control(f)
    for v in X.VARIANTS["x6"]:
        _write_role(f, v, 2.2, [0.0, -1.24, -1.81], viol=["state array 'qpos' modified outside mj_step"])
    assert _analyse(f, "x6")["outcome"].startswith("UNDECIDABLE")


def test_analyse_x4_outcomes(tmp_path, rec):
    good = {"residual_after_edit_deg": [0.0, 0.0, 1e-4], "max_cubie_robot_penetration_after_mm": 0.2}
    f = tmp_path / "a"
    _control(f)
    _write_role(f, "x4_sq", 0.4, [0.0, 0.1, 0.4], r0_deg=(0.0, 0.0, 0.1), edit=good)
    assert _analyse(f, "x4")["outcome"] == "H1 (cause 1): offset re-seat explains t18"
    f = tmp_path / "b"
    _control(f)
    _write_role(f, "x4_sq", 1.3, [0.1, 1.25, 0.3], r0_deg=(0.0, 0.0, 0.1), edit=good)
    assert _analyse(f, "x4")["outcome"].startswith("Hmc (cause 5)")
    f = tmp_path / "c"
    _control(f)
    _write_role(f, "x4_sq", 0.4, [0.0, 0.1, 0.4], edit={**good, "max_cubie_robot_penetration_after_mm": 0.8})
    assert _analyse(f, "x4")["outcome"].startswith("VOID (edit check")
    f = tmp_path / "d"
    _control(f)
    _write_role(f, "x4_sq", 0.4, [0.0, 0.1, 0.4], r0_deg=(0.0, 0.0, 0.7), edit=good)
    assert _analyse(f, "x4")["outcome"].startswith("UNDECIDABLE (E3")
    f = tmp_path / "e"
    _control(f, bi_ok=False)
    _write_role(f, "x4_sq", 0.4, [0.0, 0.1, 0.4], edit=good)
    assert _analyse(f, "x4")["outcome"].startswith("VOID (V1p or V1c")


def _write_t4(folder, role, core_rot, w, r0=(0.0, 0.0, 0.0), edit=None):
    _write_role(folder, role, core_rot, w, r0_deg=r0, edit=edit)
    z = folder / role / "rows.npz"
    Z = dict(np.load(z))
    Z["phase_names"] = np.array(["TA_t4", "TURN_t4"])
    np.savez_compressed(z, **Z)


def test_analyse_c5_outcomes(tmp_path, rec):
    good = {"residual_after_edit_deg": [0.0, 0.0, 1e-4], "max_cubie_robot_penetration_after_mm": 0.1}
    for name, rot, w, r0, outcome in (("a", 1.3, [0.2, 1.25, 0.2], (0, 0, 0.1), "cause 5"),
                                      ("b", 0.3, [0.1, 0.25, 0.1], (0, 0, 0.1), "cause 1"),
                                      ("c", 0.7, [0.1, 0.69, 0.1], (0, 0, 0.1), "mixed"),
                                      ("d", 1.3, [0.2, 1.25, 0.2], (0, 0.3, 0.0), "UNDECIDABLE (E3")):
        f = tmp_path / name
        _write_t4(f, "control", 1.4812, [0.1, -1.47, 0.1], r0=(0.17, -0.44, -0.12))
        _write_t4(f, "c5_sq", rot, w, r0=r0, edit=good)
        res = _analyse(f, "c5")
        assert res["outcome"].startswith(outcome), (name, res["outcome"])
        assert res["V1c"] and res["record_core_rot_deg"] == 1.4812


# ---- C5b (s28157 t8; added 2026-12-20 after PR2) ---------------------------------------------------------------------
@pytest.mark.parametrize("rot,w,verdict", [
    (0.3, [0.0, -0.3, 0.0], "cause 1"),
    (0.25, [0.2, 0.1, 0.1], "cause 1"),                         # <= 0.3 deg whatever the axis
    (0.55, [0.05, -0.54, 0.05], "cause 1 + half-turn push"),
    (0.31, [0.0, -0.31, 0.0], "cause 1 + half-turn push"),
    (0.55, [0.05, +0.54, 0.05], "mixed"),                       # about +y: not the fitted push direction
    (0.6, [0.4, -0.3, 0.3], "mixed"),                           # not mostly about the pad normal
    (0.99, [0.0, -0.99, 0.0], "cause 1 + half-turn push"),
    (1.0, [0.0, -1.0, 0.0], "move type"),
    (2.26, [-0.2, -2.24, -0.2], "move type")])
def test_c5b_verdict_prestated(rot, w, verdict):
    assert X.c5b_verdict(rot, w)["verdict"].startswith(verdict)


def test_c5b_disclosure_names_no_wrong_phase():
    d = X.DISCLOSURE.format(v="c5b_sq")
    assert d.startswith("DIAGNOSTIC_STATE_EDIT") and "TA_t18" not in d and "c5b_sq" in d


def _write_t8(folder, role, core_rot, w, r0=(0.0, 0.0, 0.0), edit=None):
    _write_role(folder, role, core_rot, w, r0_deg=r0, edit=edit)
    z = folder / role / "rows.npz"
    Z = dict(np.load(z))
    Z["phase_names"] = np.array(["TA_t8", "TURN_t8"])
    np.savez_compressed(z, **Z)


def test_analyse_c5b_outcomes(tmp_path, rec):
    good = {"residual_after_edit_deg": [0.0, 0.0, 1e-4], "max_cubie_robot_penetration_after_mm": 0.1}
    for name, rot, w, r0, outcome in (("a", 0.25, [0.05, -0.24, 0.05], (0, 0.1, 0), "cause 1"),
                                      ("b", 0.56, [0.05, -0.55, 0.05], (0, 0.1, 0), "cause 1 + half-turn push"),
                                      ("c", 1.2, [0.1, -1.19, 0.1], (0, 0.1, 0), "move type"),
                                      ("d", 0.56, [0.05, -0.55, 0.05], (0, 0.25, 0), "UNDECIDABLE (E3"),
                                      ("e", 0.6, [0.45, -0.3, 0.27], (0, 0.1, 0), "mixed")):
        f = tmp_path / name
        _write_t8(f, "control", 2.262743, [0.1, -2.245, -0.19], r0=(0.346, 1.014, -0.015))
        _write_t8(f, "c5b_sq", rot, w, r0=r0, edit=good)
        res = _analyse(f, "c5b")
        assert res["outcome"].startswith(outcome), (name, res["outcome"])
        assert res["V1c"] and res["record_core_rot_deg"] == 2.262743 and res["DIAGNOSTIC_STATE_EDIT"]
        assert res["edit_checks"]["E3_max_deg"] == 0.2
    f = tmp_path / "void"
    _write_t8(f, "control", 2.262743, [0.1, -2.245, -0.19], r0=(0.346, 1.014, -0.015))
    _write_t8(f, "c5b_sq", 0.56, [0.05, -0.55, 0.05], edit={**good, "max_cubie_robot_penetration_after_mm": 0.7})
    assert _analyse(f, "c5b")["outcome"].startswith("VOID (edit check")


def test_c5b_preflight_and_out_folder(tmp_path):
    X.set_target("c5b")
    try:
        code = tmp_path / "code"
        (code / "experiments" / "D41_rca_replay").mkdir(parents=True)
        (code / "experiments" / "D41_rca_replay" / "replay.py").write_text("#\n")
        (code / ".git").write_text("gitdir: C:/dev/Rubiknetic/.git/worktrees/x\n")
        (code / X.MODEL_REL).parent.mkdir(parents=True)
        (code / X.MODEL_REL).write_text("<mujoco/>")
        (code / X.TABLE_REL).parent.mkdir(parents=True)
        (code / X.TABLE_REL).write_bytes(b"npz")
        rec = tmp_path / "rec"
        rec.mkdir()
        man = tmp_path / "MANIFEST.json"
        man.write_text("{}")
        why = X.preflight(code, rec, man, HERE / "out" / "C5b")
        assert len(why) == 1 and "s28157.json" in why[0]          # the target trial's record is required
        (rec / "s28157.json").write_text("{}")
        assert X.preflight(code, rec, man, HERE / "out" / X.FOLDER["c5b"]) == []
    finally:
        X.set_target("x4")


def test_table_rel_is_the_manifest_artifact_path():
    import replay_pr2 as RP
    assert X.TABLE_REL == RP.TABLE_REL == "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz"
