"""Tests for the G3 trainer `experiments/G3_env/train/train.py` (pause/resume, SAC and PPO).

Toy environment only (`train_envs.ToyG3Env`: Dict obs {"actor": 57, "critic": 22}, 6-D action, 10-step episodes);
the MuJoCo scene is never built. At most 2 worker processes. Skipped when gymnasium / stable_baselines3 / torch are
not installed (CI's default install lacks the `rl` group). Run in WSL:

    OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -m pytest -q tests/test_g3_train.py
"""
from __future__ import annotations

import csv
import json
import pickle
import signal
import sys
from pathlib import Path

import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("stable_baselines3")
th = pytest.importorskip("torch")

import numpy as np  # noqa: E402

TRAIN_DIR = Path(__file__).resolve().parents[1] / "experiments" / "G3_env" / "train"
sys.path.insert(0, str(TRAIN_DIR))
th.set_num_threads(1)

import train as T  # noqa: E402
import train_envs as TE  # noqa: E402
from stable_baselines3 import PPO, SAC  # noqa: E402
from stable_baselines3.common.callbacks import BaseCallback  # noqa: E402
from stable_baselines3.common.vec_env import DummyVecEnv  # noqa: E402

# 2 envs x 10-step episodes in lockstep: every 20 timesteps all episodes end together (an "episode boundary").
COMMON = ["--env", "toy", "--n-envs", "2", "--seed", "3", "--buffer-size", "2000", "--batch-size", "32",
          "--net-arch", "32", "32", "--torch-threads", "1", "--ckpt", "0", "--block", "toy"]
SAC_ARGS = ["--algo", "sac", "--steps", "160", "--prefill", "40", "--save-every", "40"] + COMMON
PPO_ARGS = ["--algo", "ppo", "--steps", "60", "--prefill", "0", "--ppo-n-steps", "10", "--ppo-epochs", "2",
            "--save-every", "20"] + COMMON + ["--batch-size", "20"]


# ------------------------------------------------------------------------------------------------- helpers
def _equal(x, y, path="") -> None:
    if isinstance(x, th.Tensor):
        assert th.equal(x, y), f"tensor differs at {path}"
    elif isinstance(x, np.ndarray):
        assert np.array_equal(x, y), f"array differs at {path}"
    elif isinstance(x, dict):
        assert x.keys() == y.keys(), path
        for k in x:
            _equal(x[k], y[k], f"{path}/{k}")
    elif isinstance(x, (list, tuple)):
        assert len(x) == len(y), path
        for i, (u, v) in enumerate(zip(x, y)):
            _equal(u, v, f"{path}[{i}]")
    else:
        assert x == y, f"{path}: {x!r} != {y!r}"


def _latest(out: Path) -> Path:
    return out / "resume" / (out / "resume" / "LATEST").read_text().strip()


def _state(out: Path) -> dict:
    return json.loads((_latest(out) / "state.json").read_text())


def _rows(out: Path) -> list[list[str]]:
    with open(out / "episodes.csv", newline="") as f:
        rows = list(csv.reader(f))
    assert rows[0] == T.EP_COLUMNS
    return [r[:2] + r[3:] for r in rows[1:]]          # drop wall_s


def _sac_snapshot(out: Path) -> dict:
    m = SAC.load(str(_latest(out) / "model.zip"), device="cpu")
    with open(_latest(out) / "replay_buffer.pkl", "rb") as f:
        rb = pickle.load(f)
    return {"policy": m.policy.state_dict(), "actor_opt": m.actor.optimizer.state_dict(),
            "critic_opt": m.critic.optimizer.state_dict(), "ent_opt": m.ent_coef_optimizer.state_dict(),
            "log_ent_coef": m.log_ent_coef.detach().clone(), "n_updates": m._n_updates,
            "num_timesteps": m.num_timesteps,
            "rb": {"obs": rb.observations, "next_obs": rb.next_observations, "actions": rb.actions,
                   "rewards": rb.rewards, "dones": rb.dones, "timeouts": rb.timeouts, "pos": rb.pos,
                   "full": rb.full}}


def _ppo_snapshot(out: Path) -> dict:
    m = PPO.load(str(_latest(out) / "model.zip"), device="cpu")
    return {"policy": m.policy.state_dict(), "opt": m.policy.optimizer.state_dict(), "n_updates": m._n_updates,
            "num_timesteps": m.num_timesteps}


class RaiseSignalAt(BaseCallback):
    """Sends SIGINT to THIS process (only) once num_timesteps reaches `at`: exercises the trainer's signal pause."""

    def __init__(self, at: int):
        super().__init__()
        self.at, self.sent = at, False

    def _on_step(self) -> bool:
        if not self.sent and self.num_timesteps >= self.at:
            self.sent = True
            signal.raise_signal(signal.SIGINT)
        return True


@pytest.fixture(scope="module")
def sac_reference(tmp_path_factory):
    out = tmp_path_factory.mktemp("sac_ref") / "run"
    res = T.main(SAC_ARGS + ["--vec", "dummy", "--out", str(out)])
    assert res["status"] == "finished" and res["num_timesteps"] == 160
    return out


@pytest.fixture(scope="module")
def ppo_reference(tmp_path_factory):
    out = tmp_path_factory.mktemp("ppo_ref") / "run"
    res = T.main(PPO_ARGS + ["--vec", "dummy", "--out", str(out)])
    assert res["status"] == "finished" and res["num_timesteps"] == 60
    return out


# ------------------------------------------------------------------------------------------------- tests
def test_prefill_matches_asym_ac():
    """train.prefill_steps stores exactly what asym_ac.prefill_replay_buffer (used by train_sac.py) stores."""
    from asym_ac import prefill_replay_buffer
    args = {**T.DEFAULTS, "algo": "sac", "n_envs": 2, "buffer_size": 500, "batch_size": 16, "net_arch": [16]}
    bufs = []
    for mode in ("asym", "train"):
        venv = DummyVecEnv([lambda r=r: TE.build_toy_env(r, 2, "toy", None) for r in range(2)])
        model = T.build_model(args, venv)
        if mode == "asym":
            prefill_replay_buffer(model, 45)
        else:
            T.prefill_steps(model, venv, venv.reset(), 23)       # ceil(45 / 2) vector steps
        rb = model.replay_buffer
        bufs.append((rb.pos, rb.observations, rb.next_observations, rb.actions, rb.rewards, rb.dones, rb.timeouts))
        venv.close()
    _equal(bufs[0], bufs[1])
    assert bufs[0][0] == 23 and not np.any(bufs[0][3])          # 23 rows per env, all actions exactly 0


def test_sac_resume_equals_uninterrupted(sac_reference, tmp_path):
    """Pause in the pre-fill, then twice in learning (all at episode boundaries), resume each time: the final model,
    optimizers, entropy coefficient, replay buffer, update count and episode log equal the uninterrupted run's."""
    out = tmp_path / "run"
    r = T.main(SAC_ARGS + ["--vec", "dummy", "--out", str(out), "--pause-at-prefill", "20"])
    assert r["status"] == "paused" and r["prefill"] == 20 and r["num_timesteps"] == 0
    st = _state(out)
    assert st["phase"] == "prefill" and st["replay_buffer_size"] == 10 and st["in_progress_discarded_on_resume"] == []
    r = T.main(["--resume", str(out), "--pause-at", "60"])
    assert r["status"] == "paused" and r["num_timesteps"] == 60
    st = _state(out)
    assert st["replay_buffer_size"] == (40 + 60) // 2 and st["n_updates"] == 60
    rows_at_pause = st["episodes_rows"]
    r = T.main(["--resume", str(out), "--pause-at", "120"])
    assert r["status"] == "paused" and r["num_timesteps"] == 120          # timestep count continued
    assert _state(out)["episodes_rows"] > rows_at_pause
    r = T.main(["--resume", str(out)])
    assert r["status"] == "finished" and r["num_timesteps"] == 160

    a, b = _sac_snapshot(sac_reference), _sac_snapshot(out)
    assert b["rb"]["pos"] == (40 + 160) // 2
    _equal(a, b)
    assert _rows(sac_reference) == _rows(out)
    seeds = [(row[2], row[3]) for row in _rows(out)]                       # (env, seed)
    assert len(seeds) == len(set(seeds)), "duplicate episode in episodes.csv"
    events = [json.loads(x)["event"] for x in (out / "resume_log.jsonl").read_text().splitlines()]
    assert events.count("resume") == 3


def test_sac_mid_episode_pause_skips_seed_and_truncates_log(tmp_path):
    """Variable-length episodes, pause mid-episode: the in-progress episodes are abandoned and their seeds skipped,
    rows written after the save (simulated crash) are removed on resume, nothing is duplicated, the buffer keeps
    every stored transition and the timestep count continues."""
    out = tmp_path / "run"
    args = [x if x != "toy" else "toy_var" for x in SAC_ARGS[:-2]] + ["--block", "toy"]
    assert "toy_var" in args
    r = T.main(args + ["--vec", "dummy", "--out", str(out), "--pause-at", "34"])
    assert r["status"] == "paused" and r["num_timesteps"] == 34
    st = _state(out)
    skipped = st["in_progress_discarded_on_resume"]
    assert skipped, "the toy_var episodes should be mid-way at timestep 34"
    for s in skipped:
        assert st["next_seed"][s["env"]] == s["seed"] + 2                   # next seed of that env's sequence
    with open(out / "episodes.csv", "a", newline="") as f:                   # rows written after the save
        f.write("train,36,0.0,0,999999,U U U,4.0,True,0.0,10,,\r\n")
    r = T.main(["--resume", str(out)])
    assert r["status"] == "finished" and r["num_timesteps"] == 160
    rows = _rows(out)
    seeds = [int(row[3]) for row in rows]
    assert 999999 not in seeds and len(seeds) == len(set(seeds))
    for s in skipped:
        assert s["seed"] not in seeds
    ts = [int(row[1]) for row in rows if row[0] == "train"]
    assert ts == sorted(ts) and ts[-1] <= 160
    for env in ("0", "1"):                                                    # each env's seeds strictly increase
        es = [int(row[3]) for row in rows if row[2] == env]
        assert es == sorted(es) and all((s - 1000 - int(env)) % 2 == 0 for s in es)
    assert _state(out)["replay_buffer_size"] == (40 + 160) // 2
    ev = [json.loads(x) for x in (out / "resume_log.jsonl").read_text().splitlines()]
    assert any(e["event"] == "truncated_episode_log" for e in ev)


def test_sac_subproc_signal_pause_equals_uninterrupted(sac_reference, tmp_path):
    """Real path: SubprocVecEnv (2 spawned workers). SIGINT (raised in this process only) at timestep 80 pauses at the
    next clean point; the resumed run ends identical to the uninterrupted DummyVecEnv reference."""
    out = tmp_path / "run"
    before = signal.getsignal(signal.SIGINT)
    r = T.Run(*T.resolve_args(T.parse_args(SAC_ARGS + ["--vec", "subproc", "--out", str(out)])),
              callbacks=[RaiseSignalAt(80)]).run()
    assert r["status"] == "paused" and r["num_timesteps"] == 80
    assert signal.getsignal(signal.SIGINT) is before                       # trainer restored the handler
    r = T.main(["--resume", str(out)])
    assert r["status"] == "finished" and r["num_timesteps"] == 160
    _equal(_sac_snapshot(sac_reference), _sac_snapshot(out))
    assert _rows(sac_reference) == _rows(out)


def test_ppo_init_and_budget():
    args = {**T.DEFAULTS, "algo": "ppo", "n_envs": 2, "net_arch": [16], "batch_size": 16, "ppo_n_steps": 8,
            "log_std": -1.5}
    venv = DummyVecEnv([lambda r=r: TE.build_toy_env(r, 2, "toy", None) for r in range(2)])
    m = T.build_model(args, venv)
    assert not th.any(m.policy.action_net.weight) and not th.any(m.policy.action_net.bias)
    assert th.allclose(m.policy.log_std, th.full((6,), -1.5))
    assert m.policy.mlp_extractor.policy_net[0].in_features == 57               # actor reads "actor" only
    assert m.policy.mlp_extractor.value_net[0].in_features == 57 + 22
    venv.close()
    assert T.ppo_budget(T.DEFAULTS | {"algo": "ppo"}) == 61_440                 # ceil(60000 / 2048) * 2048
    assert T.ppo_budget(T.DEFAULTS | {"algo": "ppo", "ppo_match": "learn"}) == 51_200


def test_ppo_train_save_load_and_resume(ppo_reference, tmp_path):
    """PPO: pause at a rollout boundary (also an episode boundary), resume, finish: identical to the uninterrupted
    run. The saved model loads as the asymmetric policy and acts with a NaN critic input."""
    out = tmp_path / "run"
    r = T.main(PPO_ARGS + ["--vec", "dummy", "--out", str(out), "--pause-at", "20"])
    assert r["status"] == "paused" and r["num_timesteps"] == 20
    r = T.main(["--resume", str(out)])
    assert r["status"] == "finished" and r["num_timesteps"] == 60
    _equal(_ppo_snapshot(ppo_reference), _ppo_snapshot(out))
    assert _rows(ppo_reference) == _rows(out)
    m = PPO.load(str(out / "final_model.zip"), device="cpu")
    from asym_ac import AsymmetricActorCriticPolicy
    assert isinstance(m.policy, AsymmetricActorCriticPolicy)
    obs = {"actor": np.zeros(57, np.float32), "critic": np.full(22, np.nan, np.float32)}
    act, _ = m.predict(obs, deterministic=True)
    assert act.shape == (6,) and np.all(np.isfinite(act))


def test_ppo_signal_mid_rollout_discards_partial_rollout(tmp_path):
    out = tmp_path / "run"
    r = T.Run(*T.resolve_args(T.parse_args(PPO_ARGS + ["--vec", "dummy", "--out", str(out)])),
              callbacks=[RaiseSignalAt(30)]).run()
    assert r["status"] == "paused" and r["num_timesteps"] == 20               # the partial 2nd rollout is undone
    ev = [json.loads(x) for x in (out / "resume_log.jsonl").read_text().splitlines()]
    d = [e for e in ev if e["event"] == "ppo_rollout_discarded"]
    # the signal arrives at timestep 30; the next vector step (32) sees the flag and leaves the rollout
    assert len(d) == 1 and d[0]["timesteps_discarded"] == 12
    r = T.main(["--resume", str(out)])
    assert r["status"] == "finished" and r["num_timesteps"] == 60
    seeds = [(row[2], row[3]) for row in _rows(out)]
    assert len(seeds) == len(set(seeds))


def test_resume_rejects_changed_settings(sac_reference):
    with pytest.raises(SystemExit):
        T.main(["--resume", str(sac_reference), "--n-envs", "4"])
    with pytest.raises(SystemExit):
        T.main(SAC_ARGS + ["--vec", "dummy", "--out", str(sac_reference)])   # never overwrites a run


# ------------------------------------------------------------------------------------------------- pilot-2 options (P-154)
import gymnasium as gym  # noqa: E402
from gymnasium import spaces  # noqa: E402
from stable_baselines3.common.logger import configure  # noqa: E402

import sac_variants as SV  # noqa: E402


def _toy_venv(n=2):
    return DummyVecEnv([lambda r=r: TE.build_toy_env(r, n, "toy", None) for r in range(n)])


def _sac_kw(**kw):
    return dict(seed=5, n_envs=2, gamma=0.995, log_std=-1.0, net_arch=[32, 32], buffer_size=2000, batch_size=32, **kw)


def _model_state(m) -> dict:
    return {"policy": m.policy.state_dict(), "actor_opt": m.actor.optimizer.state_dict(),
            "critic_opt": m.critic.optimizer.state_dict(), "ent_opt": m.ent_coef_optimizer.state_dict(),
            "log_ent_coef": m.log_ent_coef.detach().clone(), "n_updates": m._n_updates,
            "num_timesteps": m.num_timesteps, "rb_actions": m.replay_buffer.actions,
            "rb_rewards": m.replay_buffer.rewards}


def test_critic_first_sac_k1_n0_bit_identical_to_stock():
    """CriticFirstSAC (copied SB3 2.9.2 update loop) with actor_delay 1 and no burn-in == stock SAC, bit for bit,
    after pre-fill and 120 learning steps on the toy env (same seeds)."""
    states, logs = [], []
    for cls in ("stock", "sub"):
        venv = _toy_venv()
        if cls == "stock":
            m = SV.build_sac(venv, **_sac_kw())
            assert type(m) is SAC
        else:
            from asym_ac import AsymmetricSACPolicy
            m = SV.CriticFirstSAC(AsymmetricSACPolicy, venv, actor_delay=1, critic_burnin=0, seed=5,
                                  learning_rate=3e-4, buffer_size=2000, batch_size=32, gamma=0.995, tau=0.005,
                                  train_freq=1, gradient_steps=2, learning_starts=0, ent_coef="auto", device="cpu",
                                  verbose=0, policy_kwargs=dict(actor_keys=("actor",), critic_keys=("actor", "critic"),
                                                                net_arch=[32, 32], critic_layer_norm=True,
                                                                zero_init_actor_mean=True, actor_log_std_bias=-1.0))
        m.set_logger(configure(None, []))
        T.prefill_steps(m, venv, venv.reset(), 20)
        m.learn(total_timesteps=120)
        states.append(_model_state(m))
        logs.append(dict(m.logger.name_to_value))
        venv.close()
    _equal(states[0], states[1])
    assert states[0]["n_updates"] == 120


def test_critic_first_sac_delay_and_burnin():
    """No actor or entropy-coefficient update in the first N gradient steps, then one every K-th global step; the
    critic is updated on every step."""
    venv = _toy_venv()
    m = SV.build_sac(venv, **_sac_kw(actor_delay=3, critic_burnin=10))
    assert type(m) is SV.CriticFirstSAC and (m.actor_delay, m.critic_burnin) == (3, 10)
    m.set_logger(configure(None, []))
    T.prefill_steps(m, venv, venv.reset(), 40, sigma=0.3, seed=1)

    def snap():
        return ({k: v.clone() for k, v in m.actor.state_dict().items()},
                {k: v.clone() for k, v in m.critic.state_dict().items()}, m.log_ent_coef.detach().clone())
    a0, c0, e0 = snap()
    m.train(gradient_steps=10, batch_size=16)                  # global steps 0-9: burn-in
    a1, c1, e1 = snap()
    _equal(a0, a1)
    assert th.equal(e0, e1) and m._n_actor_updates == 0 and m._n_updates == 10
    assert any(not th.equal(c0[k], c1[k]) for k in c0)
    m.train(gradient_steps=6, batch_size=16)                   # global steps 10-15: actor at 12 and 15
    a2, _, e2 = snap()
    assert m._n_actor_updates == 2 and m._n_updates == 16
    assert any(not th.equal(a1[k], a2[k]) for k in a1) and not th.equal(e1, e2)
    venv.close()


def test_ent_coef_init_and_target_entropy():
    venv = _toy_venv()
    m = SV.build_sac(venv, **_sac_kw(ent_coef_init=0.05, target_entropy=-9.0))
    assert type(m) is SAC and m.ent_coef == "auto_0.05" and m.target_entropy == -9.0
    assert float(th.exp(m.log_ent_coef.detach())) == pytest.approx(0.05, rel=1e-6)
    d = SV.build_sac(venv, **_sac_kw())
    assert d.ent_coef == "auto" and d.target_entropy == -6.0 and float(th.exp(d.log_ent_coef.detach())) == 1.0
    venv.close()


class _Recorder(gym.Wrapper):
    def __init__(self, env):
        super().__init__(env)
        self.actions = []

    def step(self, action):
        self.actions.append(np.array(action, copy=True))
        return self.env.step(action)


def test_prefill_sigma_stores_executed_action_and_resumes():
    """--prefill-sigma: the stored buffer action is exactly the executed action (B0 + tanh(N(0, s^2))); chunked
    (resumed) pre-fill draws the same actions; train_sac.py's asym_ac path stores the same buffer."""
    from asym_ac import prefill_replay_buffer
    bufs = []
    for mode in ("one", "chunks", "asym"):
        envs = [_Recorder(TE.build_toy_env(r, 2, "toy", None)) for r in range(2)]
        venv = DummyVecEnv([lambda e=e: e for e in envs])
        m = SV.build_sac(venv, **_sac_kw())
        if mode == "one":
            T.prefill_steps(m, venv, venv.reset(), 7, sigma=0.3, seed=4)
        elif mode == "chunks":
            obs = T.prefill_steps(m, venv, venv.reset(), 3, sigma=0.3, seed=4)
            T.prefill_steps(m, venv, obs, 4, sigma=0.3, seed=4, step0=3)
        else:                                                    # train_sac.py's closure
            k = [0]

            def fn(_obs):
                act = SV.prefill_actions(4, k[0], 2, 0.3)
                k[0] += 1
                return act
            prefill_replay_buffer(m, 14, fn, store_executed=True)
        rb = m.replay_buffer
        executed = np.stack([np.stack(e.actions) for e in envs], axis=1)          # (7, 2, 6)
        assert rb.pos == 7 and executed.dtype == np.float32 and np.array_equal(rb.actions[:7], executed)
        assert np.array_equal(executed[2], SV.prefill_actions(4, 2, 2, 0.3))
        assert np.all(np.abs(executed) < 1.0) and np.std(executed) > 0.1
        bufs.append((rb.observations, rb.next_observations, rb.actions, rb.rewards, rb.dones))
        venv.close()
    _equal(bufs[0], bufs[1])
    _equal(bufs[0], bufs[2])
    assert not SV.prefill_actions(4, 0, 2, 0.0).any()
    a = SV.prefill_actions(4, 0, 2, 0.3)                    # why: SB3's scale_action rounds noisy actions in float32
    assert not np.array_equal(m.policy.scale_action(a), a) and np.allclose(m.policy.scale_action(a), a, atol=1e-6)


class _BigCriticEnv(gym.Env):
    """Dict obs with the critic-context size (22 + 9)."""

    def __init__(self):
        self.action_space = spaces.Box(-1.0, 1.0, (6,), np.float32)
        self.observation_space = spaces.Dict({"actor": spaces.Box(-10.0, 10.0, (57,), np.float32),
                                              "critic": spaces.Box(-np.inf, np.inf, (31,), np.float32)})
        self.rng, self.t = np.random.default_rng(0), 0

    def _obs(self):
        return {k: self.rng.normal(size=s.shape).astype(np.float32) for k, s in self.observation_space.spaces.items()}

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.t = 0
        return self._obs(), {}

    def step(self, a):
        self.t += 1
        return self._obs(), float(-np.sum(np.square(a))), self.t >= 5, False, {}


def test_asym_ac_handles_the_bigger_critic():
    """critic_context: the actor still reads 57 inputs; the critics read 57 + 31; the actor ignores the critic key;
    train/save/load work."""
    venv = DummyVecEnv([_BigCriticEnv])
    m = SV.build_sac(venv, **{**_sac_kw(actor_delay=2), "n_envs": 1})
    assert m.actor.features_extractor.features_dim == 57
    assert m.critic.features_extractor.features_dim == 88 and m.critic_target.features_extractor.features_dim == 88
    m.learn(total_timesteps=30)
    o = venv.reset()
    a1, _ = m.predict(o, deterministic=True)
    a2, _ = m.predict({"actor": o["actor"], "critic": np.full_like(o["critic"], np.nan)}, deterministic=True)
    assert np.array_equal(a1, a2) and np.all(np.isfinite(a1))
    venv.close()


def test_train_cli_pilot2_options_logged_and_resumed(tmp_path):
    """train.py: the SAC options reach the model and config.json; a paused run resumes as CriticFirstSAC and ends
    bit-identical to an uninterrupted one."""
    opts = ["--actor-delay", "2", "--critic-burnin", "30", "--ent-coef-init", "0.05", "--target-entropy", "-9",
            "--prefill-sigma", "0.2", "--tail", "p6ramp", "--per-move-verdict", "--critic-context"]
    ref = tmp_path / "ref"
    r = T.main(SAC_ARGS + opts + ["--vec", "dummy", "--out", str(ref)])
    assert r["status"] == "finished"
    cfg = json.loads((ref / "config.json").read_text())
    a = cfg["args"]
    assert (a["actor_delay"], a["critic_burnin"], a["ent_coef_init"], a["target_entropy"], a["prefill_sigma"],
            a["tail"], a["per_move_verdict"], a["critic_context"]) == (2, 30, 0.05, -9.0, 0.2, "p6ramp", True, True)
    assert cfg["sac"] == {"class": "CriticFirstSAC", "ent_coef": "auto_0.05", "target_entropy_resolved": -9.0,
                          "prefill_noise_stream": "[9, seed, vector step]"}
    m = SV.CriticFirstSAC.load(str(ref / "final_model.zip"), device="cpu")
    assert (m.actor_delay, m.critic_burnin) == (2, 30) and m._n_actor_updates == (160 - 30 + 1) // 2
    out = tmp_path / "paused"
    r = T.main(SAC_ARGS + opts + ["--vec", "dummy", "--out", str(out), "--pause-at", "80"])
    assert r["status"] == "paused"
    r = T.main(["--resume", str(out)])
    assert r["status"] == "finished"
    _equal(_sac_snapshot(ref), _sac_snapshot(out))
    assert _rows(ref) == _rows(out)


def test_resume_of_a_pre_pilot2_run_uses_the_defaults(sac_reference, tmp_path):
    import shutil
    old = tmp_path / "old"
    shutil.copytree(sac_reference, old)
    cfg = json.loads((old / "config.json").read_text())
    for k in ("tail", "per_move_verdict", "critic_context", "ent_coef_init", "target_entropy", "actor_delay",
              "critic_burnin", "prefill_sigma"):
        cfg["args"].pop(k)
    (old / "config.json").write_text(json.dumps(cfg))
    args, _ = T.resolve_args(T.parse_args(["--resume", str(old)]))
    assert all(args[k] == T.DEFAULTS[k] for k in ("tail", "per_move_verdict", "critic_context", "actor_delay",
                                                  "critic_burnin", "prefill_sigma", "ent_coef_init"))

def test_prefetch_argument(sac_reference, tmp_path):
    """--prefetch (default 1) reaches the run arguments; it may be changed on --resume (timing only), and a run saved
    before the option existed resumes with the default."""
    args, _ = T.resolve_args(T.parse_args(["--algo", "sac", "--out", str(tmp_path / "a")]))
    assert args["prefetch"] == 1
    args, _ = T.resolve_args(T.parse_args(["--algo", "sac", "--out", str(tmp_path / "b"), "--prefetch", "0"]))
    assert args["prefetch"] == 0
    args, _ = T.resolve_args(T.parse_args(["--resume", str(sac_reference), "--prefetch", "2"]))
    assert args["prefetch"] == 2
    cfg = json.loads((sac_reference / "config.json").read_text())
    old = tmp_path / "old"
    import shutil
    shutil.copytree(sac_reference, old)
    del cfg["args"]["prefetch"]
    (old / "config.json").write_text(json.dumps(cfg))
    args, _ = T.resolve_args(T.parse_args(["--resume", str(old)]))
    assert args["prefetch"] == 1


def test_log_std_cap_holds_under_entropy_pressure(tmp_path):
    """P-157: with actor_log_std_max the actor's sigma never exceeds the cap, even with a large fixed entropy
    coefficient pushing it up; the cap survives save/load; without the cap the same run grows sigma."""
    sys.path.insert(0, str(TRAIN_DIR.parent / "deps_probe"))
    from asym_ac import CappedActor
    cap = -2.0

    def run(log_std_max):
        env = DummyVecEnv([lambda i=i: TE.ToyG3Env(range(i, 10_000, 2)) for i in range(2)])
        m = SV.build_sac(env, seed=0, n_envs=2, gamma=0.99, log_std=-2.0, net_arch=(32, 32), buffer_size=2000,
                         batch_size=32, ent_coef_init=1.0, target_entropy=6.0, log_std_max=log_std_max)
        m.learn(400)                                         # target entropy +6: SAC itself pushes the spread up
        obs = {k: th.as_tensor(np.stack([env.observation_space[k].sample() for _ in range(64)]))
               for k in ("actor", "critic")}
        with th.no_grad():
            _, log_std, _ = m.policy.actor.get_action_dist_params(obs)
        return m, float(log_std.max())

    m, top = run(cap)
    assert isinstance(m.policy.actor, CappedActor)
    assert top <= cap + 1e-6, top
    m.save(tmp_path / "capped")
    m2 = SAC.load(tmp_path / "capped", device="cpu")
    assert isinstance(m2.policy.actor, CappedActor) and m2.policy.actor.log_std_max == cap
    _, top_free = run(None)
    assert top_free > cap + 0.05, top_free                   # the uncapped actor's spread grows (the pilot-2 problem)
