"""Environment factories for `train.py` (UNSCORED G3 tooling).

- `build_g3_env`: the G3 environment exactly as `train_sac.py` builds it (mode "train", one environment per spawned
  process, environment `rank` takes the seeds `first_seed, first_seed + n_envs, ...` of its block, where
  `first_seed = lo + rank` on a fresh run). `first_seed` is how a resumed run continues with the next unused seeds.
  `prefetch`: G3Env's train-mode prefetch depth (timing and memory only).
- `ToyG3Env` / `build_toy_env`: a tiny CPU-only stand-in with the G3 interface (Dict observation
  {"actor": Box(57), "critic": Box(22)}, a 6-D action in [-1, 1], start seeds drawn in order from a seed iterable,
  `{"seed": s}` in the reset info, void starts skipped inside `reset`, and the G3 episode-end info keys). It exists so
  the trainer can be tested without building the MuJoCo scene. It is NOT a model of the cube task.

The factories are module-level functions (used through `functools.partial`) so that SubprocVecEnv can pickle them by
reference.
"""
from __future__ import annotations

import os
import signal
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
from gymnasium import spaces

HERE = Path(__file__).resolve().parent

TOY_SEED_BLOCKS = {"toy": (1000, 99_999)}


def _worker_setup(ignore_sigint: bool) -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    try:
        import torch
        torch.set_num_threads(1)
    except ImportError:  # pragma: no cover
        pass
    if ignore_sigint:
        # Only ever set inside a SubprocVecEnv worker: a terminal Ctrl-C then reaches the learner alone, which saves a
        # clean resume point and closes the workers itself. (SB3's worker loop otherwise exits on KeyboardInterrupt
        # without closing its environment.) SIG_IGN is inherited by the G3 episode subprocesses the worker launches.
        signal.signal(signal.SIGINT, signal.SIG_IGN)


def build_g3_env(rank: int, n_envs: int, block: str, first_seed: int | None, ignore_sigint: bool = False,
                 prefetch: int = 1, **env_kwargs):
    """env_kwargs: G3Env's pilot-2 options (tail, per_move_verdict, critic_context); none = pilot 1."""
    _worker_setup(ignore_sigint)
    sys.path.insert(0, str(HERE.parent / "env"))
    import g3_env as E
    lo, hi = E.RA.SEED_BLOCKS[block]
    start = lo + rank if first_seed is None else int(first_seed)
    return E.G3Env(mode="train", seed_block=block, seeds=range(start, hi + 1, n_envs), prefetch=prefetch,
                   **env_kwargs)


class ToyG3Env(gym.Env):
    """Ten-step (or variable-length) toy task: move a 6-D point towards a goal with the action.

    Everything in an episode (start point, goal, padding, length) is a function of the episode's start seed only, so
    two environments given the same seed sequence produce the same episodes. Seeds with `seed % void_mod == 3` are
    void starts (skipped inside `reset`, logged in `void_log`), like G3's start screening.
    """

    metadata = {"render_modes": []}

    def __init__(self, seeds, ep_len: int = 10, variable_len: bool = False, void_mod: int = 7):
        self._seeds = iter(seeds)
        self.ep_len, self.variable_len, self.void_mod = int(ep_len), bool(variable_len), int(void_mod)
        self.action_space = spaces.Box(-1.0, 1.0, (6,), np.float32)
        self.observation_space = spaces.Dict({
            "actor": spaces.Box(-10.0, 10.0, (57,), np.float32),
            "critic": spaces.Box(-np.inf, np.inf, (22,), np.float32)})
        self.void_log: list[dict] = []
        self._seed = None

    def _obs(self):
        frac = np.array([self._t / self._len])
        actor = np.concatenate([self._x, self._goal, frac, self._pad[:44]]).astype(np.float32)
        critic = np.concatenate([self._goal - self._x, self._x, frac, self._pad[44:53]]).astype(np.float32)
        return {"actor": np.clip(actor, -10.0, 10.0), "critic": critic}

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)     # seeds self.np_random only; episodes never use it (as G3Env)
        while True:
            s = int(next(self._seeds))
            if self.void_mod and s % self.void_mod == 3:
                self.void_log.append({"seed": s, "why": "toy void"})
                continue
            break
        rng = np.random.default_rng([7, s])
        self._seed, self._t = s, 0
        self._x = rng.uniform(-1.0, 1.0, 6)
        self._goal = rng.uniform(-1.0, 1.0, 6)
        self._pad = rng.normal(0.0, 1.0, 53)
        self._len = int(rng.integers(4, self.ep_len + 1)) if self.variable_len else self.ep_len
        self._mis = float(rng.uniform(3.0, 6.0))
        self._moves = " ".join(rng.choice(["U", "U'", "U2"], size=3).tolist())
        return self._obs(), {"seed": s}

    def step(self, action):
        a = np.clip(np.asarray(action, np.float64).reshape(6), -1.0, 1.0)
        self._x = self._x + 0.2 * a
        d2 = float((self._x - self._goal) @ (self._x - self._goal))
        self._t += 1
        r = -d2 / 6.0 - 0.01 * float(a @ a) / 6.0
        term = self._t >= self._len
        info = {}
        if term:
            early = self.variable_len and self._len < self.ep_len
            info = {"seed": self._seed, "moves": self._moves, "mis_bound_deg": self._mis,
                    "void_before": len(self.void_log), "decisions": self._t, "g2_pass": bool(d2 < 0.5)}
            if early:
                info["early_terminal"] = ["contact"]
        return self._obs(), r, term, False, info


def build_toy_env(rank: int, n_envs: int, block: str, first_seed: int | None, ignore_sigint: bool = False,
                  variable_len: bool = False):
    _worker_setup(ignore_sigint)
    lo, hi = TOY_SEED_BLOCKS.get(block, TOY_SEED_BLOCKS["toy"])
    start = lo + rank if first_seed is None else int(first_seed)
    return ToyG3Env(seeds=range(start, hi + 1, n_envs), variable_len=variable_len)
