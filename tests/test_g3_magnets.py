"""Tests for G3's magnet force callback (experiments/G3_env/residual/g3_magnets.py; D25 "tuned"; P-148 (4)).
Development seeds 29900-29999 only.

Three tiers (as tests/test_g3_residual.py):
  * fast (always): the direct FITPACK calls equal RectBivariateSpline.ev bit for bit (synthetic splines); the
    construction-time check raises on a mismatch; the flag defaults and plumbing exist;
  * scene (needs the git-ignored robot model and magnet tables): on the G3 two-arm model, 100 large random cube poses
    and 100 small steps, original MagnetSystem.apply vs FastApply: generalized force and stats bit-identical; a
    G3TwoArm built with fast_magnets=True has the FastApply behind TwoArm's P-130 counter, the counter counts every
    step, hold.install_magnets is restored, and 300 control steps end in the same state as with the original;
  * simulation (G3_SLOW=1; two one-move trials in FRESH subprocesses): the zero residual with the original and with
    the fast callback give the same G2 record (every field except wall time and the G3 summary), the same final
    hash and the same magnet counters.
"""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.interpolate import RectBivariateSpline

REPO = Path(__file__).resolve().parents[1]
RES_DIR = REPO / "experiments" / "G3_env" / "residual"
RES_PY = RES_DIR / "residual_arm.py"
ROBOT_XML = REPO / "third_party_cad" / "robot" / "generated" / "xarm7_g2_1305+.xml"
REQUIRE_SCENE = os.environ.get("G2_REQUIRE_SCENE") == "1"
NEEDS_SCENE = pytest.mark.skipif(not ROBOT_XML.exists() and not REQUIRE_SCENE,
                                 reason="git-ignored robot model absent (clean clone, e.g. CI)")
SLOW = pytest.mark.skipif(os.environ.get("G3_SLOW") != "1",
                          reason="two full one-move trials (~10 min each on a shared CPU); set G3_SLOW=1")
SEED = 29900


def _load(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


RA = _load("g3_residual_arm", RES_PY)
GM = RA.GM
TR, TA = RA.TR, RA.TA


# ---- fast --------------------------------------------------------------------------------------------------------------
def _splines(rng):
    x = np.linspace(0.0, 0.01, 23)
    y = np.linspace(0.002, 0.012, 17)
    return [RectBivariateSpline(x, y, rng.normal(size=(23, 17))) for _ in range(4)]


def test_direct_fitpack_equals_ev():
    rng = np.random.default_rng(29900)
    S = _splines(rng)
    GM.check_splines(S)
    xs = np.concatenate([rng.uniform(0, 0.01, 5000), np.zeros(50), S[0].tck[0]])
    ys = np.concatenate([rng.uniform(0.002, 0.012, 5000), rng.uniform(0.002, 0.012, 50),
                         rng.uniform(0.002, 0.012, len(S[0].tck[0]))])
    for s in S:
        mine = GM._ev3(s, xs, ys)
        ref = (s.ev(xs, ys), s.ev(xs, ys, dx=1), s.ev(xs, ys, dy=1))
        for a, b in zip(mine, ref):
            assert np.array_equal(a, b)


def test_check_splines_raises_on_mismatch(monkeypatch):
    S = _splines(np.random.default_rng(29901))
    real = GM._ev3                     # (scipy's .ev itself calls _fitpack, so the direct path is perturbed here)
    monkeypatch.setattr(GM, "_ev3", lambda s, x, y: tuple(v * (1 + 2.0 ** -40) for v in real(s, x, y)))
    with pytest.raises(RuntimeError):
        GM.check_splines(S)


def test_flag_plumbing():
    assert isinstance(RA.FAST_MAGNETS, bool)
    assert "fast_magnets" in inspect.signature(RA.run_trial).parameters
    assert RA.RunConfig(RA.ZeroResidual(), SEED).fast_magnets is None          # None = the module default
    assert GM.NAME == "d25_tuned"


# ---- scene -------------------------------------------------------------------------------------------------------------
@NEEDS_SCENE
def test_random_poses_bit_identical_on_two_arm_model():
    import mujoco
    sys.path.insert(0, str(REPO / "experiments" / "D25_magnet_speedup"))
    import equivalence as D25E                                 # D25's pose generator
    from rubiknetic.cube_physics.magnets import MagnetSystem
    TR.configure({}, TR.start_draw(SEED))
    m, p = TA.build(TR.L, TR.HC, TA.PAD_MU)[:2]
    ms0 = TA.H.install_magnets(m, p)                           # G2's own construction (tables, layout)
    TR.MagnetSystem.uninstall()
    try:
        for big, rseed in ((True, 29905), (False, 29906)):
            rng = np.random.default_rng(rseed)
            dA, dB = mujoco.MjData(m), mujoco.MjData(m)
            msA = MagnetSystem(m, p.pitch, p.gap, ms0.mp, tables=ms0.spline)
            msB = MagnetSystem(m, p.pitch, p.gap, ms0.mp, tables=ms0.spline)
            fa = GM.FastApply(msB)
            base = None
            for _ in range(100):
                D25E.random_layer_pose(m, dA, rng, big, base)
                if not big:
                    base = dA.qpos.copy()
                dA.qfrc_passive[:] = 0.0
                msA.apply(m, dA)
                dB.qpos[:] = dA.qpos
                mujoco.mj_kinematics(m, dB)
                mujoco.mj_comPos(m, dB)
                dB.qfrc_passive[:] = 0.0
                fa.apply(m, dB)
                assert np.array_equal(dB.qfrc_passive, dA.qfrc_passive)
                assert np.any(dA.qfrc_passive != 0.0)
                assert msB.stats == msA.stats
            assert msA.stats["calls"] == 100 and msA.stats["list_rebuilds"] >= 1
    finally:
        mujoco.set_mjcb_passive(None)


def _state_hash(r) -> str:
    d = r.d
    return hashlib.sha256(d.qpos.tobytes() + d.qvel.tobytes() + d.act.tobytes() + d.ctrl.tobytes()).hexdigest()


@NEEDS_SCENE
def test_g3twoarm_fast_wiring_counter_and_state():
    """One G3TwoArm with the fast callback (start sequence + 300 control steps) and one with the original: the fast
    callback sits behind TwoArm's P-130 counter, every step is counted, and the states are bit-identical."""
    install_before = TA.H.install_magnets
    out = {}
    for fast in (True, False):
        TR.configure({}, TR.start_draw(SEED))
        r = RA.G3TwoArm(TR.L, TR.HC, TR.DEFAULTS["grip"],
                        config=RA.RunConfig(RA.ZeroResidual(), SEED, trace=False, fast_magnets=fast))
        try:
            assert TA.H.install_magnets is install_before          # restored after the constructor
            assert r.fast_magnets is fast
            if fast:
                assert r._fast_apply is not None and r._fast_apply.ms is r.ms
                # TwoArm's counter wraps ms.apply; its closure holds the FastApply's bound apply
                inner = [c.cell_contents for c in r.ms.apply.__closure__ if callable(c.cell_contents)]
                assert any(getattr(f, "__self__", None) is r._fast_apply for f in inner)
            else:
                assert r._fast_apply is None
            r.ctrl_step(300)
            st = r.magnet_stats()
            assert st["steps_without_magnet_force"] == 0
            assert st["steps"] == st["sim_steps"] and st["force_evaluations"] >= st["steps"] > 300
            out[fast] = (_state_hash(r), st, dict(r.ms.stats))
        finally:
            TR.MagnetSystem.uninstall()
    assert out[True][0] == out[False][0]
    assert out[True][1] == out[False][1]
    assert out[True][2] == out[False][2]


# ---- simulation --------------------------------------------------------------------------------------------------------
def _strip(rec):
    return {k: v for k, v in rec.items() if k not in ("wall_s", "g3", "g3_cli")}


@NEEDS_SCENE
@SLOW
def test_zero_residual_fast_equals_original(tmp_path):
    recs = {}
    for name in ("original", "fast"):
        out = tmp_path / f"rec_{name}.json"
        cmd = [sys.executable, str(RES_PY), "--seed", str(SEED), "--moves", "U", "--policy", "zero",
               "--magnets", name, "--out", str(out)]
        p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=7200)
        assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
        recs[name] = json.loads(out.read_text())
    o, f = recs["original"], recs["fast"]
    assert o["g3"]["magnet_callback"] == "original" and f["g3"]["magnet_callback"] == GM.NAME
    assert o["final_qpos_sha256"] == f["final_qpos_sha256"]
    assert _strip(o) == _strip(f)
    assert f["trial"]["magnets"]["steps_without_magnet_force"] == 0
    print("fast vs original:", o["final_qpos_sha256"], o["wall_s"], f["wall_s"])
