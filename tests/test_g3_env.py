"""Tests for the G3 Gymnasium environment (experiments/G3_env/env/g3_env.py; UNSCORED building block; P-146, P-148).

Fast (no scene): spaces, episode specs from the seed, the observation index of the F/T peak, reward shaping
telescoping. Simulation (G3_SLOW=1 and the git-ignored robot model; each episode in a FRESH subprocess, one at a time):
  - a zero-residual eval episode reproduces the residual hook's zero run of the same start and moves bit-identically,
    and that run's G2 record equals plain G2's (B0 identity through the environment);
  - train mode terminates early with -5 on a guard stop (G2's jam block), eval mode does not.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
ENV_DIR = REPO / "experiments" / "G3_env" / "env"
sys.path.insert(0, str(ENV_DIR))
gym = pytest.importorskip("gymnasium")              # the rl dependency group (P-149); absent on CI's default sync
import g3_env as E  # noqa: E402

RA = E.RA
ROBOT_XML = REPO / "third_party_cad" / "robot" / "generated" / "xarm7_g2_1305+.xml"
REQUIRE_SCENE = os.environ.get("G2_REQUIRE_SCENE") == "1"
NEEDS_SCENE = pytest.mark.skipif(not ROBOT_XML.exists() and not REQUIRE_SCENE,
                                 reason="git-ignored robot model absent (clean clone, e.g. CI)")
SLOW = pytest.mark.skipif(os.environ.get("G3_SLOW") != "1", reason="full episodes (~10 min each); set G3_SLOW=1")
SEED = 29900


def test_spaces():
    env = E.G3Env()
    assert env.action_space.shape == (6,) and env.action_space.low.min() == -1 and env.action_space.high.max() == 1
    assert env.observation_space["actor"].shape == (RA.OBS_DIM,) == (57,)
    assert env.observation_space["critic"].shape == (E.CRITIC_DIM,) == (22,)
    assert RA.BOUNDS["roll_deg"] == 1.5                     # P-148


def test_episode_spec_from_seed_only():
    for s in range(29900, 29940):
        a, b = E.G3Env.episode_spec(s), E.G3Env.episode_spec(s)
        assert a == b
        assert E.MIS_RANGE[0] <= a["mis_bound_deg"] <= E.MIS_RANGE[1]
        mis = a["overrides"]["misalign_override"]
        assert set(mis) == {"U", "D", "F", "B", "L", "R"} and max(map(abs, mis.values())) <= a["mis_bound_deg"]
        mv = a["moves"].split()
        assert len(mv) == E.N_MOVES == 3 and set(mv) <= set(E.MOVES)
    assert E.G3Env.episode_spec(29900) != E.G3Env.episode_spec(29901)


def test_ft_peak_index():
    names = [n for n, _ in RA.OBS_FIELDS]
    assert names[[sum(k for _, k in RA.OBS_FIELDS[:i]) for i in range(len(names))].index(E.FT_PEAK_IDX)] == "ft_peak_tz"


def test_shaping_telescopes():
    env = E.G3Env()
    rng = np.random.default_rng(0)
    pots = [{"P": 0.0, "S": 0.0, "R": 0.0, "D": 0.0}] + [
        {k: float(v) for k, v in zip("PSRD", rng.normal(size=4))} for _ in range(20)]
    total = sum(env._shaping(pots[i], pots[i + 1]) for i in range(20))
    w = env.w
    end = pots[-1]
    assert total == pytest.approx(w["prog"] * end["P"] - w["slip"] * end["S"] - w["rot"] * end["R"]
                                  - w["drift"] * end["D"], abs=1e-12)


def test_unwrap_through_180():
    env = E.G3Env()
    env._phi_raw, env._phi = None, 0.0
    seq = [0.0, -60.0, -120.0, -175.0, 170.0, 110.0]     # a U2 layer passing -180 deg (wraps to +180)
    out = [env._unwrap(x) for x in seq]
    assert out[-1] == pytest.approx(-250.0) and np.all(np.diff(out) < 0)


def _episode(tmp, name, *args):
    out = tmp / f"{name}.json"
    cmd = [sys.executable, str(ENV_DIR / "g3_env.py"), "--seed", str(SEED), "--out", str(out), *args]
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=7200)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
    return json.loads(out.read_text())


def _hook(tmp, name, *args):
    out = tmp / f"{name}.json"
    spec = E.G3Env.episode_spec(SEED)
    code = (f"import sys, json; sys.path.insert(0, {str(REPO / 'experiments/G3_env/residual')!r}); "
            "import residual_arm as RA; "
            f"spec = json.loads({json.dumps(json.dumps(spec))}); "
            f"rec, _ = RA.run_trial(spec['moves'], spec['seed'], {args[0]}, spec['overrides'], trace=False); "
            f"open({str(out)!r}, 'w').write(json.dumps(rec, default=list))")
    p = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, timeout=7200)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
    return json.loads(out.read_text())


@NEEDS_SCENE
@SLOW
def test_zero_episode_equals_hook_and_g2(tmp_path):
    """B0 identity through the environment: zero actions in an eval episode give the same final state as the hook's
    ZeroResidual run of the same start and moves, and that equals plain G2's run (policy=None)."""
    ep = _episode(tmp_path, "env_zero", "--mode", "eval", "--policy", "zero")
    assert "void_start" not in ep, ep.get("void_start")
    zero = _hook(tmp_path, "hook_zero", "RA.ZeroResidual()")
    g2 = _hook(tmp_path, "hook_g2", "None")
    assert ep["terminated"] and not ep["truncated"]
    assert ep["info"]["final_qpos_sha256"] == zero["final_qpos_sha256"] == g2["final_qpos_sha256"]
    assert ep["info"]["g2_pass"] == bool(g2["pass"])
    n = ep["info"]["decisions"]
    assert 3 * 60 <= n <= 3 * 90, n                         # ~65-85 decisions per move (spec §2.3)
    assert len(ep["rewards"]) == n
    print("zero episode:", ep["info"]["g2_pass"], ep["info"]["fail_reasons"], "return", sum(ep["rewards"]))


@NEEDS_SCENE
@SLOW
def test_train_mode_terminates_on_guard_stop(tmp_path):
    """T6: with G2's jam block the F/T guard stops the first roll; train mode terminates early with R_end = -5 and
    reports why; eval mode runs the whole 3-move trial and G2 fails it."""
    tr = _episode(tmp_path, "train_jam", "--mode", "train", "--policy", "zero", "--jam")
    assert tr["terminated"] and "guard" in tr["info"]["early_terminal"], tr["info"]
    assert tr["rewards"][-1] < -4.0
    ev = _episode(tmp_path, "eval_jam", "--mode", "eval", "--policy", "zero", "--jam")
    assert ev["terminated"] and ev["info"]["g2_pass"] is False and "early_terminal" not in ev["info"]
    assert ev["info"]["decisions"] > tr["info"]["decisions"]


# ---- pilot-2 options (P-154; experiments/G3_env/PILOT2_CHANGES.md) -------------------------------------------------
MAGNET_REC = REPO / "experiments" / "G3_env" / "residual" / "results" / "magnet"
PER = {"U": 65, "U'": 65, "U2": 85}


def test_spaces_critic_context():
    """Both critic sizes; the actor space is unchanged by every option; the default child spec is pilot 1's."""
    base = E.G3Env()
    ctx = E.G3Env(critic_context=True, per_move_verdict=True, tail="p6ramp")
    assert E.CONTEXT_DIM == 9 and ctx.critic_dim == E.CRITIC_DIM + 9 == 31
    assert ctx.observation_space["critic"].shape == (31,) and base.observation_space["critic"].shape == (22,)
    assert ctx.observation_space["actor"] == base.observation_space["actor"]
    assert "critic_context" not in base._spec_for(SEED) and ctx._spec_for(SEED)["critic_context"] is True
    assert "tail" not in base._spec_for(SEED)


def _ok_assignments(fn_src: str) -> dict:
    import ast
    out = {}
    for n in ast.walk(ast.parse(fn_src)):
        if (isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Subscript)
                and ast.unparse(n.targets[0].value) == "pm"):
            key = ast.literal_eval(n.targets[0].slice)
            if key.startswith("ok_") or key == "observed_move":
                out[key] = ast.unparse(n.value).replace("TA.", "")
    return out


def test_hook_verdict_mirrors_two_arm_run():
    """The hook's per-move verdict sets the same keys with the same expressions as two_arm.run() (frozen)."""
    import inspect
    import textwrap
    a = _ok_assignments(textwrap.dedent(inspect.getsource(RA.TA.run)))
    b = _ok_assignments(textwrap.dedent(inspect.getsource(RA.g2_move_verdict)))
    assert len(a) == 13 and a == b, (set(a) ^ set(b), {k: (a[k], b.get(k)) for k in a if a[k] != b.get(k)})
    assert "TA.SOLVED" in inspect.getsource(RA.G3TwoArm.__init__)


def test_move_end_callback_signatures():
    assert RA._takes_flags(lambda arm, flags: None) and RA._takes_flags(lambda arm, flags=None: None)
    assert not RA._takes_flags(lambda arm: None)


def test_max_lattice_residual():
    from scipy.spatial.transform import Rotation
    rots = np.array([np.asarray(R) for R in RA.TA.CUBE_ROTS[:2]] + [np.asarray(R) for R in RA.TA.CUBE_ROTS])
    assert rots.shape == (26, 3, 3)
    assert RA.max_lattice_residual_deg(rots) == pytest.approx(0.0, abs=1e-5)
    rots[5] = Rotation.from_rotvec([0, 0, np.radians(3.0)]).as_matrix() @ rots[5]
    assert RA.max_lattice_residual_deg(rots) == pytest.approx(3.0, abs=1e-6)
    assert RA.max_lattice_residual_deg(rots) == pytest.approx(max(RA.TA.lattice_residual_deg(rots)), abs=1e-9)


def _priv(k=0, done=0, moves=("U", "U2", "U'")):
    return {"layer_angle_deg": 0.0, "core_slip_mm": 0.1, "core_rot_deg": 0.2, "drift_deg": 0.0,
            "core_slip_vec_mm": [0.1, 0.0, 0.0], "core_rot_vec_deg": [0.0, 0.2, 0.0], "tip_force_N": 5.0,
            "tool_torque_Nm": 0.0, "pen_cubie_mm": 0.0, "pen_pad_mm": 0.0, "contacts": [0.0] * 6,
            "t0_offset_mm": 1.0, "max_near_tilt_deg": 0.0, "near_perpendicular": 0,
            "sched": {"move_index": k, "decisions_this_move": PER[moves[k]], "decisions_done": done,
                      "decisions_per_move": PER},
            "trial_ctx": {"core_slip_total_mm": 0.5, "core_rot_total_deg": 1.0, "max_lattice_residual_deg": 2.0}}


OK_KEYS = ("ok_causal", "ok_oracle", "ok_turn_error", "ok_drift", "ok_penetration_cubie", "ok_no_nonpad_cube_contact",
           "ok_no_arm_arm", "ok_no_table", "ok_no_stand_block", "ok_drive", "ok_rollback", "ok_core_rot")


def _flags(move, bad=()):
    f = {k: k not in bad for k in OK_KEYS}
    f["ok_all"] = not bad
    f.update({"move": move, "guard_stop": False, "core_slip_mm": 0.1, "core_rot_deg": 0.5, "g2_move_ok": not bad})
    return f


def _pm(flags):
    return {**{k: v for k, v in flags.items() if k.startswith("ok_")}, "move": flags["move"], "jam_stop": None,
            "core_slip_mm": flags["core_slip_mm"], "core_rot_deg": flags["core_rot_deg"]}


CHECKS = {"start_reasons": [], "magnet_missing": False, "contact": False, "pen": False, "guard": False,
          "magnet_validity": False}


def _script(fail_move2=True, record_flags=None):
    """Child messages for seed 29900 (U U2 U'), two decisions per move; optionally move 2 fails G2's core rotation."""
    obs = np.zeros(RA.OBS_DIM, np.float32)
    f = [_flags("U"), _flags("U2", ("ok_core_rot",) if fail_move2 else ()), _flags("U'")]
    rec_flags = record_flags or f
    msgs = []
    for k, mv in enumerate(("U", "U2", "U'")):
        msgs += [("obs", obs, _priv(k, 0), mv, CHECKS), ("obs", obs, _priv(k, 1), mv, CHECKS),
                 ("move_end", _priv(k, 2), f[k])]
    rec = {"pass": not fail_move2, "fail_reasons": ["move 2 U2: ok_core_rot"] if fail_move2 else [],
           "per_move": [_pm(x) for x in rec_flags], "final_qpos_sha256": "x", "trial": {}}
    return msgs + [("done", rec)]


class _FakeEpisode:
    """Stands in for the child process: replays a scripted message list."""
    script: list = []

    def __init__(self, spec, block):
        self.spec, self.msgs, self.sent, self.stopped = spec, list(_FakeEpisode.script), [], False

    def recv(self):
        return self.msgs.pop(0)

    def send(self, a):
        self.sent.append(a)

    def stop(self):
        self.stopped = True


def _run_fake(monkeypatch, script, **kw):
    monkeypatch.setattr(E, "_Episode", _FakeEpisode)
    _FakeEpisode.script = script
    env = E.G3Env(seeds=[], **kw)
    obs, _ = env.reset(options={"start_seed": SEED})
    out = [(obs, 0.0, False, False, {})]
    while not (out[-1][2] or out[-1][3]):
        out.append(env.step(np.zeros(6)))
    return env, out


def test_per_move_verdict_train_terminates_at_failing_move(monkeypatch):
    env, out = _run_fake(monkeypatch, _script(), mode="train", per_move_verdict=True)
    obs, r, term, trunc, info = out[-1]
    assert term and not trunc and info["early_terminal"] == ["move_fail"]
    assert info["move_fail"] == {"move_index": 2, "move": "U2", "failed": ["ok_core_rot"]}
    assert len(out) - 1 == 4 and r < -4.0                     # at move 2's end, before move 3's first decision
    assert obs["critic"].shape == (22,) and not obs["critic"].any()


@pytest.mark.parametrize("kw", [dict(mode="eval", per_move_verdict=True), dict(mode="train")])
def test_per_move_verdict_eval_records_only_and_default_off(monkeypatch, kw):
    env, out = _run_fake(monkeypatch, _script(), **kw)
    obs, r, term, trunc, info = out[-1]
    assert term and len(out) - 1 == 6 and "early_terminal" not in info and info["g2_pass"] is False
    assert [f["g2_move_ok"] for f in info["move_flags"]] == [True, False, True]
    assert "harness_flag_mismatch" not in info and len(info["g2_per_move"]) == 3


@pytest.mark.parametrize("mode", ["train", "eval"])
def test_flag_mismatch_is_a_harness_error(monkeypatch, mode):
    wrong = [_flags("U"), _flags("U2"), _flags("U'")]          # the record says move 2 passed, the hook says failed
    env, out = _run_fake(monkeypatch, _script(record_flags=wrong), mode=mode)
    obs, r, term, trunc, info = out[-1]
    assert info["harness_flag_mismatch"] and "ok_core_rot" in info["harness_flag_mismatch"][0]
    assert env.void_log[-1]["why"] == "flag_mismatch"
    if mode == "train":
        assert trunc and not term and info["void"] == "flag_mismatch" and abs(r) < 1.0   # no terminal +-5
    else:
        assert term and not trunc and "void" not in info


def test_critic_context_values(monkeypatch):
    env, out = _run_fake(monkeypatch, _script(fail_move2=False), mode="eval", critic_context=True)
    crit = [o[0]["critic"] for o in out[:-1]]                  # 6 decisions: 2 per move
    assert all(c.shape == (31,) for c in crit)
    ctx = np.array([c[22:] for c in crit])
    assert np.array_equal(ctx[:, 0:3], np.repeat(np.eye(3), 2, axis=0))
    assert ctx[:, 3] == pytest.approx(np.array([215, 214, 150, 149, 65, 64]) / 215.0)
    assert ctx[0, 4:7] == pytest.approx([0.5 / 2.0, 1.0 / 2.0, 2.0 / 4.0])
    assert np.array_equal(ctx[:, 7:9], [[0, 0], [0, 0], [1, 0], [1, 0], [1, 1], [1, 1]])
    env2, out2 = _run_fake(monkeypatch, _script(fail_move2=False), mode="eval")
    assert np.array_equal(np.array([c[:22] for c in crit]), np.array([o[0]["critic"] for o in out2[:-1]]))
    assert [o[1] for o in out] == [o[1] for o in out2]                                # reward unchanged


def _episode_seed(tmp, name, seed, *args):
    out = tmp / f"{name}.json"
    cmd = [sys.executable, str(ENV_DIR / "g3_env.py"), "--seed", str(seed), "--out", str(out), *args]
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=7200)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
    return json.loads(out.read_text())


@NEEDS_SCENE
@SLOW
def test_hook_flags_equal_record_through_env_with_options(tmp_path):
    """Seed 29900 (U U2 U'), zero residual, eval, per_move_verdict + critic_context: the hook's per-move flags equal
    G2's record for every move (no harness mismatch); the final state equals plain G2's committed record (the options
    and the hook's verdict do not touch the physics); the decisions-left fraction runs from 1 down to 1/215."""
    ep = _episode_seed(tmp_path, "env_opts", SEED, "--mode", "eval", "--policy", "zero", "--per-move-verdict",
                       "--critic-context")
    info = ep["info"]
    assert ep["terminated"] and "harness_flag_mismatch" not in info, info.get("harness_flag_mismatch")
    assert len(info["move_flags"]) == len(info["g2_per_move"]) == 3
    for h, pm in zip(info["move_flags"], info["g2_per_move"]):
        assert E.ok_flags(h) == E.ok_flags(pm) and len(E.ok_flags(h)) == 13
    ref = MAGNET_REC / "episode_s29900_g2.json"
    if ref.exists():
        assert info["final_qpos_sha256"] == json.loads(ref.read_text())["final_qpos_sha256"]
    crit = np.array([ep["critic_first"]] + ep["critic"][:-1])
    assert crit.shape == (info["decisions"], 31)
    frac = crit[:, 25]
    assert frac[0] == pytest.approx(1.0) and frac[-1] == pytest.approx(1 / 215) and np.all(np.diff(frac) < 0)
    print("29900 hook g2_move_ok:", [h["g2_move_ok"] for h in info["move_flags"]], "pass", info["g2_pass"])


@NEEDS_SCENE
@SLOW
def test_hook_flags_equal_record_on_failing_moves(tmp_path):
    """Seed 29901 (U2 U2 U2; its start fails P-148 screening, so it runs through the hook, not the environment): B0
    fails G2's per-move core-rotation check; the hook's flags (2-argument callback and arm.g2_move_flags) equal the
    record's for every move, and the final state equals the committed magnet-branch record (verdict is read-only)."""
    out = tmp_path / "hook_29901.json"
    spec = E.G3Env.episode_spec(29901)
    code = (f"import sys, json; sys.path.insert(0, {str(REPO / 'experiments/G3_env/residual')!r}); "
            "import residual_arm as RA; got = []; "
            f"spec = json.loads({json.dumps(json.dumps(spec))}); "
            "rec, arm = RA.run_trial(spec['moves'], spec['seed'], RA.ZeroResidual(), spec['overrides'], trace=False, "
            "on_move_end=lambda a, f: got.append(f)); "
            "rec['cb_flags'] = got; rec['arm_flags'] = arm.g2_move_flags; "
            f"open({str(out)!r}, 'w').write(json.dumps(rec, default=str))")
    p = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, timeout=7200)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
    rec = json.loads(out.read_text())
    assert rec["cb_flags"] == rec["arm_flags"]
    assert E.flag_mismatches(rec["cb_flags"], rec["per_move"]) == []
    assert any(not pm["ok_all"] for pm in rec["per_move"])
    ref = MAGNET_REC / "episode_s29901_fast.json"
    if ref.exists():
        r0 = json.loads(ref.read_text())
        assert rec["final_qpos_sha256"] == r0["final_qpos_sha256"]
        assert [E.ok_flags(pm) for pm in rec["per_move"]] == [E.ok_flags(pm) for pm in r0["per_move"]]
    print("29901 per-move ok_all:", [pm["ok_all"] for pm in rec["per_move"]],
          "g2_move_ok:", [h["g2_move_ok"] for h in rec["cb_flags"]], rec["fail_reasons"])
