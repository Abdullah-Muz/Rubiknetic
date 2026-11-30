"""Tests for the G3 residual building block (experiments/G3_env/residual/residual_arm.py; spec
experiments/PHASE_3_G3_ENV_SPEC.md DRAFT §3, §4.1, §8). Development seeds 29900-29999 only (G4 keeps 29800-29899; P-148 era).

Three tiers:
  * fast (always): policies, seed guard, observation layout, a source scan of the actor observation builder;
  * scene (needs the git-ignored robot model, as G2's scene tests; ~1-2 min, one scene built in this process): frames
    and signs of the residual (E4), zero residual leaves the setpoints bit-identical, the actor observation ignores
    cube state (O3), the guard latch;
  * simulation (G3_SLOW=1; ~25 min measured on a shared CPU): five full one-move G2 trials, each in a FRESH subprocess, run one after the
    other: plain G2, the zero residual (B0 identity, E1), a constant residual (positive control, bounds), a J7-only
    residual at its full bound (1.5 deg since P-148; 3 deg tripped G2's stall rule) (G2's 2 deg stall rule, Q2) and B1 (random; window and hold, E2, E5, E6).
    Every G3 record must keep G2's magnet counter (steps_without_magnet_force == 0) and integrity checks.
"""
from __future__ import annotations

import ast
import importlib.util
import inspect
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
RES_PY = REPO / "experiments" / "G3_env" / "residual" / "residual_arm.py"
ROBOT_XML = REPO / "third_party_cad" / "robot" / "generated" / "xarm7_g2_1305+.xml"
REQUIRE_SCENE = os.environ.get("G2_REQUIRE_SCENE") == "1"
NEEDS_SCENE = pytest.mark.skipif(not ROBOT_XML.exists() and not REQUIRE_SCENE,
                                 reason="git-ignored robot model absent (clean clone, e.g. CI)")
SLOW = pytest.mark.skipif(os.environ.get("G3_SLOW") != "1",
                          reason="full simulation runs (~25 min measured on a shared CPU); set G3_SLOW=1")
SEED = 29900
DT = 0.0005


def _load(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


RA = _load("g3_residual_arm", RES_PY)
TR, TA = RA.TR, RA.TA


# ---- fast --------------------------------------------------------------------------------------------------------------
def test_policies():
    obs = np.zeros(RA.OBS_DIM, np.float32)
    assert np.array_equal(RA.ZeroResidual()(obs), np.zeros(6))
    c = RA.ConstantResidual([0.1, -0.2, 0.3, -0.4, 0.5, -0.6])
    assert np.array_equal(c(obs), [0.1, -0.2, 0.3, -0.4, 0.5, -0.6])
    r1, r2, r3 = RA.RandomResidual(29800), RA.RandomResidual(29800), RA.RandomResidual(29801)
    a1 = np.array([r1(obs) for _ in range(50)])
    assert np.array_equal(a1, np.array([r2(obs) for _ in range(50)]))           # deterministic per seed
    assert not np.array_equal(a1, np.array([r3(obs) for _ in range(50)]))
    assert np.all(np.abs(a1) <= 1.0) and np.abs(a1).max() > 0.9
    ref = np.random.default_rng([3, 29800, 2]).uniform(-1, 1, (50, 6))          # the spec's stream [3, seed, 2]
    assert np.array_equal(a1, ref)
    half = np.array([RA.RandomResidual(29800, 0.5)(obs) for _ in range(20)])
    assert np.abs(half).max() <= 0.5


def test_seed_guard():
    for s in (29900, 29999):
        RA.check_seed(s)
    for s in (29800, 29899, 30000, 30500, 40000, 100000):
        with pytest.raises(ValueError):
            RA.check_seed(s)


def test_observation_layout_and_bounds_block():
    assert RA.OBS_DIM == 57 and len({n for n, _ in RA.OBS_FIELDS}) == len(RA.OBS_FIELDS)
    assert RA.POS_BOUND_M == 0.003 and RA.BOUNDS["roll_deg"] == 1.5 and RA.BOUNDS["tilt_deg_per_component"] == 2.0
    assert RA.POLICY_EVERY == 100 and TR.SIM_DT == DT


ACTOR_SELF_ATTRS = {"d", "m", "_mv", "qB", "vB", "qA", "aA", "aB", "bodyB", "p_d", "a_d", "RBt", "e1", "e2", "_ft",
                    "_tare", "roll0", "roll_cmd", "q_grip", "_phase", "_a"}


def _actor_source_findings(src: str) -> list[str]:
    """Whitelist scan of an observation builder's code (docstring dropped): every `self.` and `d.` attribute it reads,
    and the index of every qpos/qvel/xpos/xmat/ctrl read, must be robot-side."""
    fn = ast.parse(textwrap.dedent(src)).body[0]
    fn.body = [s for s in fn.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    out = []
    for n in ast.walk(fn):
        if isinstance(n, ast.Attribute) and ast.unparse(n.value) == "self" and n.attr not in ACTOR_SELF_ATTRS:
            out.append(f"self.{n.attr}")
        if isinstance(n, ast.Attribute) and ast.unparse(n.value) == "d" and n.attr not in (
                "qpos", "qvel", "ctrl", "xpos", "xmat"):
            out.append(f"d.{n.attr}")
        if isinstance(n, ast.Subscript) and ast.unparse(n.value) in ("d.qpos", "d.qvel") and ast.unparse(
                n.slice) not in ("self.qB", "self.vB", "self.qA", "self.q_grip"):
            out.append(ast.unparse(n))
        if isinstance(n, ast.Subscript) and ast.unparse(n.value) in ("d.xpos", "d.xmat", "d.ctrl") and ast.unparse(
                n.slice) not in ("self.bodyB", "self.aB", "self.aA"):
            out.append(ast.unparse(n))
    return out


def test_actor_observation_source_reads_no_cube_state():
    """O2 (static part): the actor observation builder reads only whitelisted robot-side attributes and addresses
    (no readout, core, contacts, cvel, accumulators, privileged snapshot or raw sensordata); the policy is called
    with the observation only. Positive control: the scan flags a builder that reads the cube."""
    src = inspect.getsource(RA.G3TwoArm.actor_observation)
    assert "d.qpos[self.qB]" in src
    assert _actor_source_findings(src) == []
    bad = ("def f(self):\n    d = self.d\n    a = self.ro.poses(d)\n    b = d.xpos[self.core]\n"
           "    c = d.qpos[:]\n    e = d.contact\n    return a, b, c, e\n")
    assert set(_actor_source_findings(bad)) == {"self.ro", "self.core", "d.xpos[self.core]", "d.qpos[:]", "d.contact"}
    adv = ast.unparse(ast.parse(textwrap.dedent(inspect.getsource(RA.G3TwoArm._advance))))
    calls = [n for n in ast.walk(ast.parse(adv)) if isinstance(n, ast.Call) and ast.unparse(n.func) == "self.cfg.policy"]
    assert len(calls) == 1 and ast.unparse(calls[0]) == "self.cfg.policy(obs.copy())"


# ---- scene (one G3TwoArm built in this process) --------------------------------------------------------------------
@pytest.fixture(scope="module")
def arm():
    TR.configure({}, TR.start_draw(SEED))
    r = RA.G3TwoArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=RA.RunConfig(RA.ZeroResidual(), SEED, trace=False))
    try:
        yield r
    finally:
        TR.MagnetSystem.uninstall()


def _window_ctx(r, move="U", w=150):
    """A synthetic in-window context (P3 close, w steps in) for direct calls, without simulating."""
    from rubiknetic.cube_logic import parse
    mv = parse(move)[0]
    sgn = -1.0 if mv.quarter_turns in (1, 2) else 1.0
    n_roll = 2000 if mv.quarter_turns != 2 else 4000
    r._mv = {"move": move, "qt": mv.quarter_turns, "s": r.roll_sign * sgn, "n_roll": n_roll, "m_step": 0, "w": w,
             "calls": [], "bounds": {"P3": (0, 3217), "P4": (3217, 3817), "P5": (3817, 3817 + n_roll),
                                     "P6": (3817 + n_roll, 4417 + n_roll)},
             "win_len": 4417 + n_roll, "q_w0": r.d.qpos[r.qB].copy(), "clipped": 0, "latch_k": None}
    r._phase, r._latched = "P3", False
    r._priv_move_start()
    return mv


def _capture(r, a, move="U"):
    """Calls G3TwoArm.impedance / j7_control with action a and returns what G2's controller saw (p_d, a_d, j7)."""
    seen = {}
    orig_imp, orig_j7 = TA.TwoArm.impedance, TA.TwoArm.j7_control

    def imp(self):
        seen["p_d"], seen["a_d"] = self.p_d.copy(), self.a_d.copy()

    def j7(self):
        seen["j7"] = list(self.j7)
    _window_ctx(r, move)
    r._a = np.array(a, float)
    r._advance = lambda: None                                    # instance attribute: no policy query, no sampling
    TA.TwoArm.impedance, TA.TwoArm.j7_control = imp, j7
    try:
        p0, a0, j0 = r.p_d, r.a_d, r.j7
        r.impedance()
        r.j7_control()
        assert r.p_d is p0 and r.a_d is a0 and r.j7 is j0          # nominal setpoints restored
    finally:
        TA.TwoArm.impedance, TA.TwoArm.j7_control = orig_imp, orig_j7
        del r._advance
    return seen


@NEEDS_SCENE
def test_zero_residual_setpoints_bit_identical(arm):
    r = arm
    r.j7 = [r.roll0 + 0.3, 0.5, 1.0]
    seen = _capture(r, np.zeros(6))
    assert np.array_equal(seen["p_d"], r.p_d) and np.array_equal(seen["a_d"], r.a_d)
    assert seen["j7"] == r.j7


@NEEDS_SCENE
def test_frames_signs_and_bounds(arm):
    """E3/E4: +1 on a[i] (i < 3) moves the effective p_d by +3 mm along e_i of T; +1 on a[3] (a[4]) rotates a_d
    right-handed by 2 deg about e1 (e2); +1 on a[5] moves the J7 target 1.5 deg (P-148) further in the commanded roll direction,
    for U and U'; out-of-range actions are clipped by the decision step (see the simulation tests)."""
    from scipy.spatial.transform import Rotation
    r = arm
    r.j7 = [r.roll0, 0.0, 0.0]
    for i in range(3):
        a = np.zeros(6)
        a[i] = 1.0
        dp = _capture(r, a)["p_d"] - r.p_d
        assert np.allclose(dp, 0.003 * r.RBt[:, i], atol=1e-15)
        assert np.allclose(-dp, _capture(r, -a)["p_d"] - r.p_d, atol=1e-15)
    for i, e in ((3, r.e1), (4, r.e2)):
        a = np.zeros(6)
        a[i] = 1.0
        want = Rotation.from_rotvec(np.radians(2.0) * e).apply(r.a_d)
        got = _capture(r, a)["a_d"]
        assert np.allclose(got, want, atol=1e-14)
        assert np.degrees(np.arccos(np.clip(got @ r.a_d, -1, 1))) == pytest.approx(2.0, abs=1e-9)
    a = np.ones(6)                                                    # box corner: tilt 2*sqrt(2) deg, |dp| 5.2 mm
    s = _capture(r, a)
    assert np.degrees(np.arccos(np.clip(s["a_d"] @ r.a_d, -1, 1))) == pytest.approx(2 * np.sqrt(2), abs=1e-6)
    assert np.allclose(r.RBt.T @ (s["p_d"] - r.p_d), [0.003] * 3, atol=1e-15)
    from rubiknetic.cube_logic import parse
    for move in ("U", "U'", "U2"):
        a = np.zeros(6)
        a[5] = 1.0
        s = _capture(r, a, move)
        mv = parse(move)[0]
        A = r.roll_sign * (-np.pi / 2 * {1: 1, 2: 2, 3: -1}[mv.quarter_turns])       # G2's commanded displacement
        d7 = s["j7"][0] - r.j7[0]
        assert d7 == pytest.approx(np.sign(A) * np.radians(1.5), abs=1e-15), move
        assert s["j7"][1:] == r.j7[1:]                                # rate and acceleration stay nominal


@NEEDS_SCENE
def test_actor_observation_ignores_cube_state(arm):
    """O3 (as test_controllers_ignore_cube_state): scrambling every cube joint state leaves the actor observation
    bit-identical. Positive controls: the privileged (critic) observation changes; arm B's own state changes the
    actor observation. The wrist F/T enters only through samples taken by the step loop (a robot-side sensor)."""
    import mujoco
    r = arm
    m, d = r.m, r.d
    _window_ctx(r)
    r._ft.clear()
    for _ in range(10):
        r._ft.append(np.arange(6.0))
    r._tare = np.full(6, 0.5)
    mujoco.mj_forward(m, d)
    before, priv0 = r.actor_observation(), r.privileged_observation()
    assert before.shape == (57,) and before.dtype == np.float32 and np.all(np.isfinite(before))
    core = m.body("core").id
    cube_j = [j for j in range(m.njnt) if m.body_rootid[m.jnt_bodyid[j]] == core]
    nq = {mujoco.mjtJoint.mjJNT_FREE: 7, mujoco.mjtJoint.mjJNT_BALL: 4}
    nv = {mujoco.mjtJoint.mjJNT_FREE: 6, mujoco.mjtJoint.mjJNT_BALL: 3}
    q = sorted({a for j in cube_j for a in range(m.jnt_qposadr[j], m.jnt_qposadr[j] + nq.get(m.jnt_type[j], 1))})
    v = sorted({a for j in cube_j for a in range(m.jnt_dofadr[j], m.jnt_dofadr[j] + nv.get(m.jnt_type[j], 1))})
    assert len(cube_j) >= 21
    q0, v0 = d.qpos.copy(), d.qvel.copy()
    try:
        rng = np.random.default_rng(0)
        d.qpos[q] += rng.normal(0.0, 0.05, len(q))
        d.qvel[v] += rng.normal(0.0, 0.5, len(v))
        mujoco.mj_forward(m, d)
        assert np.array_equal(before, r.actor_observation())                     # bit-identical
        priv1 = r.privileged_observation()
        assert priv1 != priv0                                                    # the critic can see it
        d.qpos[:], d.qvel[:] = q0, v0
        d.qpos[r.qB[2]] += 0.01                                                  # arm B's own state matters
        mujoco.mj_forward(m, d)
        assert not np.array_equal(before, r.actor_observation())
    finally:
        d.qpos[:], d.qvel[:] = q0, v0
        mujoco.mj_forward(m, d)
        r._ft.clear()


@NEEDS_SCENE
def test_guard_latch(arm):
    """Spec §3.3 item 3: set_roll with zero rate and acceleration while rolling (G2's F/T or stall freeze) latches
    the J7 residual to 0 and moves the phase to hold; roll-loop calls (nonzero rate) and calls outside a roll do not."""
    r = arm
    j7 = list(r.j7)
    try:
        _window_ctx(r)
        r.acc["rolling"] = False
        r.set_roll(r.roll0)                                            # the hold after a normal roll: no latch
        assert not r._latched
        r.acc["rolling"] = True
        r._phase = "P5"
        r.set_roll(r.roll0 + 0.1, 0.3, 0.01)                           # a roll-loop command
        assert not r._latched
        r.set_roll(r.roll0 + 0.1)                                      # the freeze
        assert r._latched and r._phase == "P6"
        r._a = np.ones(6)
        assert r._residual()[2] == 0.0                                 # J7 offset latched to 0
        assert np.any(r._residual()[0] != 0.0)                         # position residual still held
    finally:
        r.acc["rolling"], r._latched, r._phase, r.j7 = False, False, "idle", j7
        r._a = np.zeros(6)


# ---- simulation runs (fresh subprocesses, one at a time) -------------------------------------------------------------
RUNS = {
    "g2": ["--policy", "g2"],
    "zero": ["--policy", "zero"],
    "const": ["--policy", "const", "--const", "0.5,0.5,0.5,0.5,0.5,0.5"],
    "j7max": ["--policy", "const", "--const", "0,0,0,0,0,1"],
    "b1": ["--policy", "random", "--bound", "1.0"],
}


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    out = {}
    base = Path(os.environ.get("G3_RUN_DIR") or tmp_path_factory.mktemp("g3runs"))
    base.mkdir(parents=True, exist_ok=True)
    for name, args in RUNS.items():
        rec_p, tr_p = base / f"rec_{name}.json", base / f"tr_{name}.npz"
        if not rec_p.exists():                                        # G3_RUN_DIR lets a rerun reuse the records
            cmd = [sys.executable, str(RES_PY), "--seed", str(SEED), "--moves", "U", "--out", str(rec_p)] + args
            if name != "g2":
                cmd += ["--trace", str(tr_p)]
            p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=3600)
            assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
        out[name] = (json.loads(rec_p.read_text()), dict(np.load(tr_p)) if tr_p.exists() else None)
    return out


def _strip(rec):
    return {k: v for k, v in rec.items() if k not in ("wall_s", "g3", "g3_cli")}


@NEEDS_SCENE
@SLOW
def test_b0_identity(runs):
    """E1: the zero residual through the subclass gives G2's record: every field except wall time, including
    final_qpos_sha256, every per-move value and the magnet counts."""
    g2, zero = runs["g2"][0], runs["zero"][0]
    print("B0 hashes", g2["final_qpos_sha256"], zero["final_qpos_sha256"])
    assert g2["final_qpos_sha256"] == zero["final_qpos_sha256"]
    assert _strip(g2) == _strip(zero)
    assert g2["pass"] and zero["pass"]
    mv = zero["g3"]["moves"][0]
    assert mv["win_len"] == 6417 and mv["n_calls"] == 65 and mv["call_steps"] == list(range(0, 6417, 100))
    assert mv["latch_k"] is None and zero["g3"]["max_abs"] == {"dp_T_mm": 0.0, "v_deg": 0.0, "tilt_deg": 0.0,
                                                               "dq7_deg": 0.0}


@NEEDS_SCENE
@SLOW
def test_constant_residual_positive_control_and_bounds(runs):
    """A constant residual (half the bounds on every component) changes the trajectory but not the state at the
    window start (E2); the applied setpoint offsets equal the commanded ones and never exceed the bounds. J7 then
    follows nominal + 0.75 deg (half of the P-148 bound), well clear of G2's 2 deg stall rule."""
    zero, (c, tr) = runs["zero"][0], runs["const"]
    assert c["final_qpos_sha256"] != zero["final_qpos_sha256"]
    assert c["g3"]["moves"][0]["state_sha256_at_window_start"] == zero["g3"]["moves"][0]["state_sha256_at_window_start"]
    ph = tr["phase"]
    win = np.isin(ph, [RA.PH[p] for p in RA.WINDOW])
    assert np.allclose(tr["dp_T_mm"][win], 1.5, atol=1e-12)
    assert np.allclose(tr["v_deg"][win], 1.0, atol=1e-12)
    assert np.allclose(tr["dq7_deg"][win], 0.75, atol=1e-12)
    assert np.allclose(tr["tilt_deg"][win], np.sqrt(2.0), atol=1e-9)
    assert np.abs(tr["dp_T_mm"]).max() <= 3.0 + 1e-12 and np.abs(tr["v_deg"]).max() <= 2.0 + 1e-12
    assert np.abs(tr["dq7_deg"]).max() <= 1.5 + 1e-12 and tr["tilt_deg"].max() <= 2 * np.sqrt(2) + 1e-9
    pm = c["per_move"][0]
    assert pm["jam_stop"] is None and pm["j7_lag_max_deg"] < 2.0
    print("const: pass", c["pass"], c["fail_reasons"], "j7 lag", pm["j7_lag_max_deg"])


@NEEDS_SCENE
@SLOW
def test_j7_full_bound_stays_clear_of_g2_stall_guard(runs):
    """Q2 / E8 with the P-148 bound: a constant full-bound J7 residual (+1.5 deg) keeps J7's lag behind G2's
    nominal command under the 2 deg stall rule, so no guard stop and no latch. (With D2's original 3 deg the
    stall rule tripped ~20 ms into the roll, which is why P-148 lowered the bound.)"""
    rec, tr = runs["j7max"]
    pm = rec["per_move"][0]
    assert pm["jam_stop"] is None, pm["jam_stop"]
    mv = rec["g3"]["moves"][0]
    k0, k1 = mv["win_start_k"], mv["win_end_k"]
    assert mv["latch_k"] is None
    assert np.allclose(tr["dq7_deg"][k0:k1], 1.5 * mv["s"], atol=1e-12)
    assert pm["j7_lag_max_deg"] < 2.0
    print("j7 full bound: pass", rec["pass"], rec["fail_reasons"], "j7 lag", pm["j7_lag_max_deg"])


@NEEDS_SCENE
@SLOW
def test_window_hold_and_tail(runs):
    """E2/E5/E6 with B1 (random residual at the full bounds): no residual before the window and the same state at its
    start as B0; the policy is queried exactly at window steps 0, 100, ... with a zero-order hold between queries;
    after the open command the last action is held (P7), ramped to 0 on a cosine over the roll-back (P8)."""
    rec, tr = runs["b1"]
    zero = runs["zero"][0]
    mv = rec["g3"]["moves"][0]
    k0, k1, k8 = mv["win_start_k"], mv["win_end_k"], mv["p8_k"]
    ph, dp, dq7 = tr["phase"], tr["dp_T_mm"], tr["dq7_deg"]
    n = len(ph)
    assert n == rec["g3"]["control_steps"] == rec["trial"]["magnets"]["steps"]
    assert mv["state_sha256_at_window_start"] == zero["g3"]["moves"][0]["state_sha256_at_window_start"]
    assert np.all(dp[:k0] == 0.0) and np.all(dq7[:k0] == 0.0) and np.all(tr["v_deg"][:k0] == 0.0)
    assert set(ph[:k0].tolist()) <= {RA.PH["idle"], RA.PH["P2"]}
    assert np.all(np.isin(ph[k0:k1], [RA.PH[p] for p in RA.WINDOW]))
    calls = mv["call_steps"]
    assert calls == list(range(0, k1 - k0, 100)) and len(calls) == len(tr["act"]) == mv["n_calls"]
    acts = tr["act"]
    assert np.all(np.abs(acts) <= 1.0) and np.abs(acts).max() > 0.9
    assert np.array_equal(acts, np.random.default_rng([3, SEED, 2]).uniform(-1, 1, acts.shape))
    for i, w in enumerate(calls):                                     # zero-order hold, frame T, bounds
        seg = slice(k0 + w, k0 + min(w + 100, k1 - k0))
        assert np.allclose(dp[seg], 3.0 * acts[i, :3], atol=1e-12)
        assert np.allclose(tr["v_deg"][seg], 2.0 * acts[i, 3:5], atol=1e-12)
    latch = mv["latch_k"]
    if latch is not None:
        assert np.all(dq7[latch:] == 0.0)
    assert np.all(ph[k1:k8] == RA.PH["P7"]) and np.allclose(dp[k1:k8], 3.0 * acts[-1, :3], atol=1e-12)
    p8 = dp[k8:k8 + 2000]
    assert np.all(ph[k8:k8 + 2000] == RA.PH["P8"]) and len(p8) == 2000
    f = 0.5 + 0.5 * np.cos(np.pi * np.arange(1, 2001) / 2000)
    assert np.allclose(p8, f[:, None] * 3.0 * acts[-1, :3], atol=1e-12)
    assert np.all(dp[k8 + 1999] == 0.0)                              # cos(pi) = -1 exactly: the ramp ends at 0
    assert np.abs(dp).max() <= 3.0 + 1e-12 and np.abs(dq7).max() <= 3.0 + 1e-12
    assert n == k8 + 2000                                             # the move (and the trial) ends after P8
    print("B1: pass", rec["pass"], rec["fail_reasons"], "latch", latch)


@NEEDS_SCENE
@SLOW
def test_magnet_counter_and_integrity_under_subclass(runs):
    """P-130 / M1: every G3 run keeps G2's per-step magnet counter and integrity checks (no abort, no edit-audit
    violation, clean model audit)."""
    for name in ("zero", "const", "j7max", "b1"):
        rec = runs[name][0]
        mag = rec["trial"]["magnets"]
        assert mag["steps_without_magnet_force"] == 0, name
        assert mag["steps"] == mag["sim_steps"] == round(rec["sim_time_s"] / DT) == rec["g3"]["control_steps"], name
        assert TR._integrity_reasons(rec) == [], name
        assert rec["trial"]["model_audit"] == runs["g2"][0]["trial"]["model_audit"], name   # E16: no model change


def test_layer_angle_circular_mean_across_the_wrap():
    """P-156: the U2 end (-180 deg) must not jump when single cubies read +180 instead of -180."""
    cm = RA.circular_mean_deg
    assert abs(cm([10.0] * 8) - 10.0) < 1e-9
    at_target = [-179.5] * 8
    for k in range(9):
        a = [179.5] * k + [-179.5] * (8 - k)
        d = (cm(a) - cm(at_target) + 180.0) % 360.0 - 180.0
        assert abs(d) <= 1.0 + 1e-9, (k, cm(a))
    assert abs(float(np.mean([179.5] + [-179.5] * 7)) - (-134.625)) < 1e-9   # the old plain mean: a 45 deg jump
