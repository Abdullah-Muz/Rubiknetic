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
