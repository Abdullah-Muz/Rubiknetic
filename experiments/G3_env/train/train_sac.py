"""G3 SAC training (UNSCORED pilot first, P-151): asymmetric SAC residual policy on the G3 environment.

- Environment: `../env/g3_env.py` (P-148 format), mode "train", one environment per spawned process (SubprocVecEnv).
  Environment i takes the training seeds of its block in the order seed_lo + i, seed_lo + i + n_envs, ...
- Policy: `../deps_probe/asym_ac.py` AsymmetricSACPolicy (actor reads "actor" only; critics read "actor" + "critic";
  critic LayerNorm; actor mean initialised to 0). Proven by its 5 tests in the project venv (2026-11-28).
- The replay buffer is pre-filled with zero-residual (B0) transitions, then learning starts at once (learning_starts=0,
  so SAC's uniform warm-up never mixes random residuals into the B0 data).
- Update-to-data ratio 1: gradient_steps = n_envs per vector step.
- Logs: every finished episode (seed, moves, misalignment bound, G2 pass, return, decisions, early-terminal reason,
  void starts) to episodes.csv; SB3's own CSV log; checkpoints every `--ckpt` steps; run config and versions.
Usage (WSL, repo root):
  OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python experiments/G3_env/train/train_sac.py --out DIR \
      --steps 50000 --prefill 10000 --n-envs 8 --seed 0 [--block pilot_train]
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "env"))
sys.path.insert(0, str(HERE.parent / "deps_probe"))


def make_env(rank: int, n_envs: int, block: str, prefetch: int = 1):
    def _init():
        import os
        os.environ.setdefault("OMP_NUM_THREADS", "1")
        import torch
        torch.set_num_threads(1)
        import g3_env as E
        lo, hi = E.RA.SEED_BLOCKS[block]
        return E.G3Env(mode="train", seed_block=block, seeds=range(lo + rank, hi + 1, n_envs), prefetch=prefetch)
    return _init


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--steps", type=int, default=50_000)
    ap.add_argument("--prefill", type=int, default=10_000)
    ap.add_argument("--n-envs", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--block", default="pilot_train")
    ap.add_argument("--ckpt", type=int, default=25_000)
    ap.add_argument("--log-std", type=float, default=-1.0, help="initial actor log-std bias (exploration spread)")
    ap.add_argument("--gamma", type=float, default=0.995,
                    help="discount; 0.995 (horizon ~200 decisions) because an episode is ~215 decisions and the G2 "
                         "pass/fail reward comes at its end (0.99^215 = 0.11)")
    ap.add_argument("--prefetch", type=int, default=1,
                    help="G3 episodes kept launched ahead per environment (one ~0.5 GB MuJoCo process each; timing "
                         "only, results unchanged)")
    a = ap.parse_args()

    import numpy as np
    import torch
    import gymnasium
    import stable_baselines3 as sb3
    from stable_baselines3 import SAC
    from stable_baselines3.common.callbacks import BaseCallback, CheckpointCallback, CallbackList
    from stable_baselines3.common.logger import configure
    from stable_baselines3.common.vec_env import SubprocVecEnv
    from asym_ac import AsymmetricSACPolicy, prefill_replay_buffer
    import mujoco

    torch.set_num_threads(2)
    a.out.mkdir(parents=True, exist_ok=True)
    cfg = {**{k: (str(v) if isinstance(v, Path) else v) for k, v in vars(a).items()},
           "versions": {"python": platform.python_version(), "sb3": sb3.__version__, "torch": torch.__version__,
                        "gymnasium": gymnasium.__version__, "numpy": np.__version__, "mujoco": mujoco.__version__},
           "torch_threads_learner": torch.get_num_threads(), "worker_threads": 1, "started": time.time()}
    (a.out / "config.json").write_text(json.dumps(cfg, indent=1))

    env = SubprocVecEnv([make_env(i, a.n_envs, a.block, a.prefetch) for i in range(a.n_envs)], start_method="spawn")
    model = SAC(AsymmetricSACPolicy, env, seed=a.seed, learning_rate=3e-4, buffer_size=300_000, batch_size=256,
                gamma=a.gamma, tau=0.005, train_freq=1, gradient_steps=a.n_envs, learning_starts=0,
                ent_coef="auto", device="cpu", verbose=0,
                policy_kwargs=dict(actor_keys=("actor",), critic_keys=("actor", "critic"), net_arch=[256, 256],
                                   critic_layer_norm=True, zero_init_actor_mean=True, actor_log_std_bias=a.log_std))
    model.set_logger(configure(str(a.out / "sb3_log"), ["csv"]))

    ep_f = open(a.out / "episodes.csv", "w", newline="")
    ep_w = csv.writer(ep_f)
    ep_w.writerow(["phase", "timesteps", "wall_s", "env", "seed", "moves", "mis_bound_deg", "g2_pass", "return",
                   "decisions", "early_terminal", "void"])
    t0 = time.time()
    returns = np.zeros(a.n_envs)

    def log_infos(phase, ts, rewards, dones, infos):
        returns[:] += rewards
        for i, (d, info) in enumerate(zip(dones, infos)):
            if d:
                ep_w.writerow([phase, ts, round(time.time() - t0, 1), i, info.get("seed"), info.get("moves"),
                               info.get("mis_bound_deg"), info.get("g2_pass"), round(float(returns[i]), 4),
                               info.get("decisions"), "|".join(info.get("early_terminal", [])), info.get("void", "")])
                ep_f.flush()
                returns[i] = 0.0

    # pre-fill with B0 (zero residual) transitions, logging the episodes it completes
    orig_step = env.step

    def logged_step(actions):
        obs, rew, dones, infos = orig_step(actions)
        log_infos("prefill", 0, rew, dones, infos)
        return obs, rew, dones, infos
    env.step = logged_step
    n_pre = prefill_replay_buffer(model, a.prefill) if a.prefill > 0 else 0
    env.step = orig_step
    returns[:] = 0.0

    class EpisodeLog(BaseCallback):
        def _on_step(self) -> bool:
            log_infos("train", self.num_timesteps, self.locals["rewards"], self.locals["dones"], self.locals["infos"])
            return True

    ckpt = CheckpointCallback(save_freq=max(1, a.ckpt // a.n_envs), save_path=str(a.out / "checkpoints"),
                              name_prefix="sac")
    model.learn(total_timesteps=a.steps, callback=CallbackList([EpisodeLog(), ckpt]), reset_num_timesteps=True)
    model.save(str(a.out / "final_model"))
    cfg.update({"prefill_transitions": n_pre, "finished": time.time(), "wall_s": time.time() - t0})
    (a.out / "config.json").write_text(json.dumps(cfg, indent=1))
    ep_f.close()
    env.close()
    print(f"done: {a.steps} steps, prefill {n_pre}, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
