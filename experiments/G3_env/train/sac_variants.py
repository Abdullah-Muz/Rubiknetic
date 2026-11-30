"""SAC construction shared by `train_sac.py` and `train.py`, and the pilot-2 SAC options (UNSCORED G3 tooling; P-154).

- `build_sac(...)`: the pilot-1 SAC (AsymmetricSACPolicy, lr 3e-4, tau 0.005, train_freq 1, gradient_steps = n_envs,
  learning_starts 0, ent_coef "auto") with the pilot-2 options:
    ent_coef_init   initial entropy coefficient of the learned temperature (SB3's "auto_<x>"; None = "auto", i.e. 1.0)
    target_entropy  SB3's target entropy (None = "auto", i.e. -6 for the 6-D action)
    actor_delay K   actor and entropy-coefficient updates only on every K-th gradient step (C3, critic first)
    critic_burnin N no actor or entropy-coefficient update in the first N gradient steps of the run (C3)
  With K = 1 and N = 0 the stock `stable_baselines3.SAC` class is used (pilot 1's code path exactly); otherwise
  `CriticFirstSAC`, whose update loop is SB3 2.9.2's `SAC.train` copied line by line with the actor/entropy part gated.
  tests/test_g3_train.py checks that CriticFirstSAC with K = 1, N = 0 is bit-identical to stock SAC.
- `prefill_actions(seed, step, n_envs, sigma)`: the pre-fill action of vector step `step`: exactly 0 for sigma = 0
  (pilot 1, B0), else tanh(N(0, sigma^2)) per component from the stream [9, seed, step] (stateless, so a resumed
  pre-fill draws the same actions). `buffer_action`: with noise the stored action is bit for bit the executed action
  (SB3's scale_action, the identity on [-1, 1]^6 only mathematically, rounds it by ~1e-8 in float32; tested).
"""
from __future__ import annotations

import numpy as np
import torch as th
from torch.nn import functional as F

from stable_baselines3 import SAC
from stable_baselines3.common.utils import polyak_update


class CriticFirstSAC(SAC):
    """SB3 2.9.2 SAC with delayed / burnt-in actor and entropy-coefficient updates (critic first, P-154 C3).

    Gradient step g (counted over the whole run, `self._n_updates + gradient_step`) updates the actor and the entropy
    coefficient iff g >= critic_burnin and g % actor_delay == 0. The critic and its target are updated on every step,
    exactly as in SAC.train. On steps without an actor update the current policy's action is not sampled at the
    replay observations (it is only needed for the actor and entropy losses); the target still uses the current
    entropy coefficient."""

    def __init__(self, *args, actor_delay: int = 1, critic_burnin: int = 0, **kwargs):
        if int(actor_delay) < 1 or int(critic_burnin) < 0:
            raise ValueError("actor_delay >= 1 and critic_burnin >= 0")
        self.actor_delay, self.critic_burnin = int(actor_delay), int(critic_burnin)
        self._n_actor_updates = 0
        super().__init__(*args, **kwargs)

    def train(self, gradient_steps: int, batch_size: int = 64) -> None:
        # ---- from here: SB3 2.9.2 sac.py SAC.train, unchanged except where marked "C3" ----
        # Switch to train mode (this affects batch norm / dropout)
        self.policy.set_training_mode(True)
        # Update optimizers learning rate
        optimizers = [self.actor.optimizer, self.critic.optimizer]
        if self.ent_coef_optimizer is not None:
            optimizers += [self.ent_coef_optimizer]

        # Update learning rate according to lr schedule
        self._update_learning_rate(optimizers)

        ent_coef_losses, ent_coefs = [], []
        actor_losses, critic_losses = [], []
        n_actor = 0

        for gradient_step in range(gradient_steps):
            g = self._n_updates + gradient_step                                          # C3
            update_actor = g >= self.critic_burnin and g % self.actor_delay == 0         # C3
            # Sample replay buffer
            replay_data = self.replay_buffer.sample(batch_size, env=self._vec_normalize_env)  # type: ignore[union-attr]
            # For n-step replay, discount factor is gamma**n_steps (when no early termination)
            discounts = replay_data.discounts if replay_data.discounts is not None else self.gamma

            # We need to sample because `log_std` may have changed between two gradient steps
            if self.use_sde:
                self.actor.reset_noise()

            if update_actor:                                                              # C3
                # Action by the current actor for the sampled state
                actions_pi, log_prob = self.actor.action_log_prob(replay_data.observations)
                log_prob = log_prob.reshape(-1, 1)

            ent_coef_loss = None
            if self.ent_coef_optimizer is not None and self.log_ent_coef is not None:
                # Important: detach the variable from the graph
                # so we don't change it with other losses
                # see https://github.com/rail-berkeley/softlearning/issues/60
                ent_coef = th.exp(self.log_ent_coef.detach())
                assert isinstance(self.target_entropy, float)
                if update_actor:                                                          # C3
                    ent_coef_loss = -(self.log_ent_coef * (log_prob + self.target_entropy).detach()).mean()
                    ent_coef_losses.append(ent_coef_loss.item())
            else:
                ent_coef = self.ent_coef_tensor

            ent_coefs.append(ent_coef.item())

            # Optimize entropy coefficient, also called
            # entropy temperature or alpha in the paper
            if ent_coef_loss is not None and self.ent_coef_optimizer is not None:
                self.ent_coef_optimizer.zero_grad()
                ent_coef_loss.backward()
                self.ent_coef_optimizer.step()

            with th.no_grad():
                # Select action according to policy
                next_actions, next_log_prob = self.actor.action_log_prob(replay_data.next_observations)
                # Compute the next Q values: min over all critics targets
                next_q_values = th.cat(self.critic_target(replay_data.next_observations, next_actions), dim=1)
                next_q_values, _ = th.min(next_q_values, dim=1, keepdim=True)
                # add entropy term
                next_q_values = next_q_values - ent_coef * next_log_prob.reshape(-1, 1)
                # td error + entropy term
                target_q_values = replay_data.rewards + (1 - replay_data.dones) * discounts * next_q_values

            # Get current Q-values estimates for each critic network
            # using action from the replay buffer
            current_q_values = self.critic(replay_data.observations, replay_data.actions)

            # Compute critic loss
            critic_loss = 0.5 * sum(F.mse_loss(current_q, target_q_values) for current_q in current_q_values)
            assert isinstance(critic_loss, th.Tensor)  # for type checker
            critic_losses.append(critic_loss.item())  # type: ignore[union-attr]

            # Optimize the critic
            self.critic.optimizer.zero_grad()
            critic_loss.backward()
            self.critic.optimizer.step()

            if update_actor:                                                              # C3
                # Compute actor loss
                # Alternative: actor_loss = th.mean(log_prob - qf1_pi)
                # Min over all critic networks
                q_values_pi = th.cat(self.critic(replay_data.observations, actions_pi), dim=1)
                min_qf_pi, _ = th.min(q_values_pi, dim=1, keepdim=True)
                actor_loss = (ent_coef * log_prob - min_qf_pi).mean()
                actor_losses.append(actor_loss.item())

                # Optimize the actor
                self.actor.optimizer.zero_grad()
                actor_loss.backward()
                self.actor.optimizer.step()
                n_actor += 1                                                              # C3

            # Update target networks
            if gradient_step % self.target_update_interval == 0:
                polyak_update(self.critic.parameters(), self.critic_target.parameters(), self.tau)
                # Copy running stats, see GH issue #996
                polyak_update(self.batch_norm_stats, self.batch_norm_stats_target, 1.0)

        self._n_updates += gradient_steps
        self._n_actor_updates += n_actor                                                  # C3

        self.logger.record("train/n_updates", self._n_updates, exclude="tensorboard")
        self.logger.record("train/n_actor_updates", self._n_actor_updates, exclude="tensorboard")   # C3
        self.logger.record("train/ent_coef", np.mean(ent_coefs))
        if len(actor_losses) > 0:                                                         # C3: may be empty
            self.logger.record("train/actor_loss", np.mean(actor_losses))
        self.logger.record("train/critic_loss", np.mean(critic_losses))
        if len(ent_coef_losses) > 0:
            self.logger.record("train/ent_coef_loss", np.mean(ent_coef_losses))


def sac_class(actor_delay: int = 1, critic_burnin: int = 0):
    return SAC if (int(actor_delay) == 1 and int(critic_burnin) == 0) else CriticFirstSAC


def build_sac(env, *, seed: int, n_envs: int, gamma: float, log_std: float, net_arch=(256, 256),
              buffer_size: int = 300_000, batch_size: int = 256, ent_coef_init: float | None = None,
              target_entropy: float | None = None, actor_delay: int = 1, critic_burnin: int = 0,
              log_std_max: float | None = None):
    """Pilot 1's SAC (train_sac.py) plus the pilot-2 options; the defaults reproduce pilot 1's constructor call."""
    from asym_ac import AsymmetricSACPolicy
    cls = sac_class(actor_delay, critic_burnin)
    kw = dict(seed=seed, learning_rate=3e-4, buffer_size=buffer_size, batch_size=batch_size, gamma=gamma, tau=0.005,
              train_freq=1, gradient_steps=n_envs, learning_starts=0,
              ent_coef="auto" if ent_coef_init is None else f"auto_{float(ent_coef_init)!r}", device="cpu", verbose=0,
              policy_kwargs=dict(actor_keys=("actor",), critic_keys=("actor", "critic"), net_arch=list(net_arch),
                                 critic_layer_norm=True, zero_init_actor_mean=True, actor_log_std_bias=log_std))
    if log_std_max is not None:                       # P-157: cap the exploration spread (None = pilot 1 / 2 run 1)
        kw["policy_kwargs"]["actor_log_std_max"] = float(log_std_max)
    if target_entropy is not None:
        kw["target_entropy"] = float(target_entropy)
    if cls is CriticFirstSAC:
        kw.update(actor_delay=int(actor_delay), critic_burnin=int(critic_burnin))
    return cls(AsymmetricSACPolicy, env, **kw)


def buffer_action(model, action: np.ndarray, sigma: float) -> np.ndarray:
    """The action stored in the replay buffer for an executed pre-fill action. sigma == 0: SB3's own
    `policy.scale_action(action)` (pilot 1's code path; exact for 0). sigma > 0: the executed action itself, because
    scale_action on the [-1, 1] box is the identity only mathematically: in float32, 2 (a + 1) / 2 - 1 rounds a noisy
    action by up to ~1e-7 (found by tests/test_g3_train.py), so the critic would be trained on a slightly different
    action than the one executed."""
    if float(sigma) == 0.0:
        return model.policy.scale_action(action)
    sp = model.action_space
    if not (np.all(sp.low == -1.0) and np.all(sp.high == 1.0)):
        raise ValueError("pre-fill noise needs the [-1, 1] action box")
    return np.array(action, dtype=sp.dtype, copy=True)


def prefill_actions(seed: int, step: int, n_envs: int, sigma: float, action_dim: int = 6) -> np.ndarray:
    """Pre-fill actions of vector step `step` (n_envs, action_dim), float32: zeros for sigma == 0 (B0, pilot 1), else
    B0 + tanh(N(0, sigma^2)) residual from the stateless stream [9, seed, step]."""
    if float(sigma) == 0.0:
        return np.zeros((n_envs, action_dim), dtype=np.float32)
    rng = np.random.default_rng([9, int(seed), int(step)])
    return np.tanh(rng.normal(0.0, float(sigma), (n_envs, action_dim))).astype(np.float32)
