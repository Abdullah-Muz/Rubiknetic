"""G3 trainer for SAC (B2) and PPO (B3) with pause/resume (UNSCORED tooling; P-146 D4/D5, P-151).

`train_sac.py` (the pilot's script) is kept as is and not imported. This script builds the same environment
(`train_envs.py` `build_g3_env` = train_sac's `make_env`), the same SAC model and the same per-episode CSV log, and
adds PPO and pause/resume. See README.md in this folder.

SAC (B2) -- identical settings to train_sac.py
  AsymmetricSACPolicy (actor reads "actor"; critics read "actor" + "critic"; critic LayerNorm; actor mean zero-init;
  actor log-std bias --log-std), lr 3e-4, buffer 300k, batch 256, gamma --gamma (default 0.995, as train_sac.py
  since c819ba6), tau 0.005, train_freq 1 vector step, gradient_steps = n_envs (update-to-data ratio 1),
  learning_starts 0, ent_coef auto. The replay buffer is pre-filled
  with --prefill zero-residual (B0) transitions first (same loop as asym_ac.prefill_replay_buffer, made resumable).

PPO (B3)
  AsymmetricActorCriticPolicy (pi reads "actor"; value function reads "actor" + "critic"), action_net zero-init (mean
  residual exactly 0), explicit log_std_init = --log-std (default -1.0, the same number as SAC's log-std bias: initial
  spread sigma = e^-1 = 0.37 in normalised action units; SAC squashes tanh(N(0, 0.37)), PPO clips N(0, 0.37) to the
  box, so the initial exploration spreads match to within the tanh compression), net_arch pi [256, 256], vf [256, 256],
  value-branch LayerNorm on (--ppo-vf-ln, mirrors SAC's critic LayerNorm), lr 3e-4, gamma --gamma (as SAC), GAE 0.95,
  clip 0.2, n_epochs 10, minibatch 256 (as SAC's batch), n_steps 256 per environment (2048 transitions per update at
  8 environments), ent_coef 0, vf_coef 0.5, max_grad_norm 0.5; SB3's defaults otherwise (Tanh, orthogonal init).
  Matching rule (environment transitions): PPO's budget = SAC's --steps + --prefill (--ppo-match total, default),
  because SAC's B0 pre-fill also costs simulator transitions; or --steps alone (--ppo-match learn). The budget is
  rounded UP to whole rollouts (n_steps x n_envs) and recorded in config.json. Gradient updates are NOT matched (SAC
  does one per transition, PPO n_epochs x transitions / batch per rollout); that is inherent to the two algorithms.
  B0 data: PPO is on-policy and has no replay buffer, so no B0 pre-fill is collected or used. Its zero-init mean makes
  its deterministic policy B0 at the start; its first rollouts are B0 plus Gaussian exploration.

Pilot-2 options (P-154; defaults reproduce pilot 1; ../PILOT2_CHANGES.md)
  Environment (SAC and PPO): --tail spec|zero|p6ramp, --per-move-verdict, --critic-context (G3 env only; the toy env
  ignores them). SAC only (sac_variants.py): --ent-coef-init, --target-entropy, --actor-delay K, --critic-burnin N
  (CriticFirstSAC when K > 1 or N > 0, also on resume), --prefill-sigma S (pre-fill with B0 + tanh(N(0, S^2)),
  stateless stream [9, seed, vector step], so a resumed pre-fill draws the same actions). A run saved before these
  options existed resumes with their defaults.

Pause / resume
  Every --save-every environment transitions (learning timesteps, and separately pre-fill transitions), on SIGINT /
  SIGTERM, at --pause-at, and at the end, the learner atomically writes DIR/resume/ckpt_*/ (model.zip; replay
  buffer for SAC; rng.pkl with Python / NumPy / torch / action-space RNG states; state.json with the timestep count,
  the episodes.csv byte length and row count, and each environment's next unused start seed) and then repoints
  DIR/resume/LATEST at it. `--resume DIR` continues from LATEST: episodes.csv is truncated to the saved length (rows
  written after the save are re-run, never duplicated), the environments restart from their saved next seeds.
  Limits (honest): an episode in progress at the save that has already produced transitions is abandoned on resume
  and its seed skipped (its transitions stay in SAC's buffer; it gets no episodes.csv row; it is listed in
  resume_log.jsonl); an episode that has started but not stepped is restarted from its seed. PPO pauses on a signal
  mid-rollout by discarding the partial rollout (its timesteps are subtracted again; episodes it completed are listed
  in resume_log.jsonl, not episodes.csv; their seeds are skipped). A second signal aborts without saving.

Usage (WSL, repo root):
  OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python experiments/G3_env/train/train.py --algo sac --out DIR \
      --steps 50000 --prefill 10000 --n-envs 8 --seed 0 [--block pilot_train] [--save-every 5000]
  OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python experiments/G3_env/train/train.py --resume DIR [--steps N]
"""
from __future__ import annotations

import argparse
import csv
import functools
import json
import math
import os
import pickle
import platform
import random
import shutil
import signal
import sys
import time
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
for _p in (HERE, HERE.parent / "env", HERE.parent / "deps_probe"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

EP_COLUMNS = ["phase", "timesteps", "wall_s", "env", "seed", "moves", "mis_bound_deg", "g2_pass", "return",
              "decisions", "early_terminal", "void"]                      # identical to train_sac.py
RESUMABLE_OVERRIDES = ("steps", "pause_at", "pause_at_prefill", "save_every", "prefetch")   # prefetch: timing only
STATE_VERSION = 1


# ---------------------------------------------------------------------------------------------------- arguments
def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--algo", choices=("sac", "ppo"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--resume", type=Path, help="continue the run in DIR from its last save")
    ap.add_argument("--steps", type=int, help="learning timesteps (SAC); PPO's budget follows --ppo-match [50000]")
    ap.add_argument("--prefill", type=int, help="B0 transitions pre-filled into SAC's buffer [10000]")
    ap.add_argument("--n-envs", type=int, help="[8]")
    ap.add_argument("--seed", type=int, help="[0]")
    ap.add_argument("--block", help="seed block [pilot_train]")
    ap.add_argument("--ckpt", type=int, help="keep a model snapshot every N learning timesteps [25000]")
    ap.add_argument("--log-std", type=float, help="SAC log-std bias / PPO log_std_init [-1.0]")
    ap.add_argument("--gamma", type=float, help="discount, SAC and PPO [0.995, as train_sac.py]")
    ap.add_argument("--save-every", type=int, help="resume point every N transitions [5000]")
    ap.add_argument("--keep", type=int, help="resume points kept on disk [2]")
    ap.add_argument("--pause-at", type=int, help="pause (save and exit) once learning timesteps >= N")
    ap.add_argument("--pause-at-prefill", type=int, help=argparse.SUPPRESS)
    ap.add_argument("--env", choices=("g3", "toy", "toy_var"), help="[g3]; toy* = CPU stand-in for tests")
    ap.add_argument("--vec", choices=("subproc", "dummy"), help="[subproc]; dummy is allowed for toy envs only")
    ap.add_argument("--torch-threads", type=int, help="learner torch threads [2, as train_sac]")
    ap.add_argument("--prefetch", type=int, help="G3 episodes kept launched ahead per environment (train mode; one "
                    "~0.5 GB MuJoCo process each; timing only, results unchanged) [1]")
    ap.add_argument("--buffer-size", type=int, help="SAC replay buffer [300000]")
    ap.add_argument("--batch-size", type=int, help="SAC batch / PPO minibatch [256]")
    ap.add_argument("--net-arch", type=int, nargs="+", help="hidden layers of every network [256 256]")
    ap.add_argument("--ppo-n-steps", type=int, help="PPO rollout length per environment [256]")
    ap.add_argument("--ppo-epochs", type=int, help="[10]")
    ap.add_argument("--ppo-match", choices=("total", "learn"), help="PPO budget = steps + prefill | steps [total]")
    ap.add_argument("--ppo-vf-ln", action=argparse.BooleanOptionalAction, default=None, help="[on]")
    # pilot-2 options (P-154); defaults = pilot 1
    ap.add_argument("--tail", choices=("spec", "zero", "p6ramp"), help="residual after the roll [spec]")
    ap.add_argument("--per-move-verdict", action=argparse.BooleanOptionalAction, default=None,
                    help="train: end the episode with -5 when a move fails G2's per-move checks [off]")
    ap.add_argument("--critic-context", action=argparse.BooleanOptionalAction, default=None,
                    help="episode context in the critic vector [off]")
    ap.add_argument("--ent-coef-init", type=float, help="SAC initial entropy coefficient [auto = 1.0]")
    ap.add_argument("--target-entropy", type=float, help="SAC target entropy [auto = -6]")
    ap.add_argument("--actor-delay", type=int, help="SAC actor/entropy update every K gradient steps [1]")
    ap.add_argument("--critic-burnin", type=int, help="SAC: no actor/entropy update in the first N gradient steps [0]")
    ap.add_argument("--prefill-sigma", type=float, help="SAC pre-fill residual noise sigma [0 = exact B0]")
    return ap.parse_args(argv)


DEFAULTS = dict(steps=50_000, prefill=10_000, n_envs=8, seed=0, block="pilot_train", ckpt=25_000, log_std=-1.0,
                gamma=0.995, save_every=5_000, keep=2, pause_at=None, pause_at_prefill=None, env="g3", vec="subproc",
                torch_threads=2, buffer_size=300_000, batch_size=256, net_arch=[256, 256], ppo_n_steps=256,
                 ppo_epochs=10, ppo_match="total", ppo_vf_ln=True,
                 tail="spec", per_move_verdict=False, critic_context=False, ent_coef_init=None, target_entropy=None,
                 actor_delay=1, critic_burnin=0, prefill_sigma=0.0, prefetch=1)
ENV_OPTIONS = ("tail", "per_move_verdict", "critic_context")


def resolve_args(a: argparse.Namespace) -> tuple[dict, dict | None]:
    """Return (run arguments, resume state or None)."""
    given = {k: v for k, v in vars(a).items() if v is not None and k not in ("out", "resume", "algo")}
    if a.resume is None:
        if a.out is None or a.algo is None:
            raise SystemExit("--algo and --out are required for a new run (or use --resume DIR)")
        if (a.out / "config.json").exists():
            raise SystemExit(f"{a.out} already holds a run; use --resume {a.out} or another --out")
        args = {**DEFAULTS, **given, "algo": a.algo, "out": str(a.out)}
        if args["env"] == "g3" and args["vec"] != "subproc":
            raise SystemExit("the G3 environment needs --vec subproc (one environment per process)")
        return args, None
    out = a.resume
    bad = sorted(k for k in given if k not in RESUMABLE_OVERRIDES)
    if bad or a.algo is not None or a.out is not None:
        raise SystemExit(f"on --resume only {RESUMABLE_OVERRIDES} may be given; got {bad or ['--algo/--out']}")
    cfg = json.loads((out / "config.json").read_text())
    # a pause point given to an earlier segment is not inherited (it would pause again at once)
    # DEFAULTS first: a run saved before the pilot-2 options or --prefetch existed resumes with their defaults
    args = {**DEFAULTS, **cfg["args"], "pause_at": None, "pause_at_prefill": None, **given, "out": str(out)}
    latest = (out / "resume" / "LATEST").read_text().strip()
    state = json.loads((out / "resume" / latest / "state.json").read_text())
    state["_dir"] = str(out / "resume" / latest)
    return args, state


# ---------------------------------------------------------------------------------------------------- signals
class StopFlag:
    def __init__(self):
        self.requested, self.signum, self._old = False, None, {}

    def _handler(self, signum, frame):
        if self.requested:                      # second signal: abort now, no save (the last save stays valid)
            raise KeyboardInterrupt
        self.requested, self.signum = True, signum
        print(f"[train] signal {signum}: pausing at the next clean point (repeat to abort without saving)",
              flush=True)

    def install(self):
        for s in (signal.SIGINT, signal.SIGTERM):
            try:
                self._old[s] = signal.signal(s, self._handler)
            except ValueError:                  # not the main thread: no signal pause
                pass

    def restore(self):
        for s, h in self._old.items():
            signal.signal(s, h)


# ---------------------------------------------------------------------------------------------------- env + ledger
def make_venv(args: dict, first_seeds: list):
    from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv
    import train_envs as TE
    n, sub = args["n_envs"], args["vec"] == "subproc"
    if args["env"] == "g3":
        env_kw = {k: args[k] for k in ENV_OPTIONS}
        fns = [functools.partial(TE.build_g3_env, i, n, args["block"], first_seeds[i], sub,
                                 prefetch=args["prefetch"], **env_kw) for i in range(n)]
    else:
        fns = [functools.partial(TE.build_toy_env, i, n, args["block"], first_seeds[i], sub,
                                 args["env"] == "toy_var") for i in range(n)]
    venv = SubprocVecEnv(fns, start_method="spawn") if sub else DummyVecEnv(fns)
    return EpisodeLedger(venv)


def _ledger_base():
    from stable_baselines3.common.vec_env import VecEnvWrapper
    return VecEnvWrapper


class EpisodeLedger(_ledger_base()):
    """VecEnv wrapper kept in the learner: per-env episode return, current start seed (from the reset info) and steps
    since reset; finished episodes become pending episodes.csv rows (written by the trainer after each chunk)."""

    def __init__(self, venv):
        super().__init__(venv)
        import numpy as np
        n = venv.num_envs
        self.returns = np.zeros(n)
        self.cur_seed = [None] * n
        self.steps_in_ep = [0] * n
        self.pending: list[list] = []
        self.phase = "train"
        self.ts_fn = lambda: 0
        self.wall_fn = lambda: 0.0

    def _new_episode(self, i):
        info = self.venv.reset_infos[i] or {}
        self.cur_seed[i] = info.get("seed")
        self.steps_in_ep[i] = 0
        self.returns[i] = 0.0

    def reset(self):
        obs = self.venv.reset()
        self.reset_infos = list(self.venv.reset_infos)
        for i in range(self.num_envs):
            self._new_episode(i)
        return obs

    def step_wait(self):
        obs, rew, dones, infos = self.venv.step_wait()
        self.reset_infos = list(self.venv.reset_infos)
        self.returns += rew
        ts = self.ts_fn()
        for i, (d, info) in enumerate(zip(dones, infos)):
            self.steps_in_ep[i] += 1
            if d:
                self.pending.append([self.phase, ts, round(self.wall_fn(), 1), i, info.get("seed"), info.get("moves"),
                                     info.get("mis_bound_deg"), info.get("g2_pass"), round(float(self.returns[i]), 4),
                                     info.get("decisions"), "|".join(info.get("early_terminal", [])),
                                     info.get("void", "")])
                self._new_episode(i)
        return obs, rew, dones, infos

    def next_seeds(self) -> list:
        """Next unused start seed per env: the current episode's seed if it has not stepped yet, else the next one
        in the env's sequence (stride n_envs)."""
        return [s if (s is None or k == 0) else s + self.num_envs for s, k in zip(self.cur_seed, self.steps_in_ep)]

    def in_progress(self) -> list:
        return [{"env": i, "seed": s, "steps": k} for i, (s, k) in enumerate(zip(self.cur_seed, self.steps_in_ep))
                if k > 0]


# ---------------------------------------------------------------------------------------------------- model
def build_model(args: dict, venv):
    from torch import nn  # noqa: F401
    from stable_baselines3 import PPO
    from asym_ac import AsymmetricActorCriticPolicy
    import sac_variants as SV
    arch = list(args["net_arch"])
    if args["algo"] == "sac":                       # = train_sac.py's model (same helper); pilot-2 options logged
        return SV.build_sac(venv, seed=args["seed"], n_envs=args["n_envs"], gamma=args["gamma"],
                            log_std=args["log_std"], net_arch=arch, buffer_size=args["buffer_size"],
                            batch_size=args["batch_size"], ent_coef_init=args["ent_coef_init"],
                            target_entropy=args["target_entropy"], actor_delay=args["actor_delay"],
                            critic_burnin=args["critic_burnin"])
    return PPO(AsymmetricActorCriticPolicy, venv, seed=args["seed"], learning_rate=3e-4, n_steps=args["ppo_n_steps"],
               batch_size=args["batch_size"], n_epochs=args["ppo_epochs"], gamma=args["gamma"], gae_lambda=0.95,
               clip_range=0.2, ent_coef=0.0, vf_coef=0.5, max_grad_norm=0.5, device="cpu", verbose=0,
               policy_kwargs=dict(actor_keys=("actor",), critic_keys=("actor", "critic"),
                                  net_arch=dict(pi=arch, vf=arch), vf_layer_norm=args["ppo_vf_ln"],
                                  zero_init_action_net=True, log_std_init=args["log_std"]))


def ppo_budget(args: dict) -> int:
    base = args["steps"] + (args["prefill"] if args["ppo_match"] == "total" else 0)
    roll = args["ppo_n_steps"] * args["n_envs"]
    return math.ceil(base / roll) * roll


def get_rng_state(model) -> dict:
    import numpy as np
    import torch as th
    return {"python": random.getstate(), "numpy": np.random.get_state(), "torch": th.get_rng_state(),
            "action_space": model.action_space.np_random.bit_generator.state}


def set_rng_state(model, st: dict) -> None:
    import numpy as np
    import torch as th
    random.setstate(st["python"])
    np.random.set_state(st["numpy"])
    th.set_rng_state(st["torch"])
    model.action_space.np_random.bit_generator.state = st["action_space"]


def prefill_steps(model, venv, obs, n_steps: int, sigma: float = 0.0, seed: int = 0, step0: int = 0):
    """`n_steps` vector steps of zero-residual (B0) transitions into model.replay_buffer; returns the last obs.
    Same storage as asym_ac.prefill_replay_buffer (scaled action, terminal_observation as next_obs, infos for
    timeouts); tests/test_g3_train.py checks the buffers are identical. sigma > 0 (pilot 2): the action of vector step
    step0 + i is sac_variants.prefill_actions(seed, step0 + i, n_envs, sigma), B0 + tanh(N(0, sigma^2)); the stored
    action is the executed one."""
    import sac_variants as SV
    n, shape = venv.num_envs, model.action_space.shape
    for j in range(n_steps):
        action = SV.prefill_actions(seed, step0 + j, n, sigma, shape[0])
        buffer_action = SV.buffer_action(model, action, sigma)       # = scale_action(action) for sigma == 0
        new_obs, rewards, dones, infos = venv.step(action)
        next_obs = deepcopy(new_obs)
        for i, done in enumerate(dones):
            term = infos[i].get("terminal_observation")
            if done and term is not None:
                if isinstance(next_obs, dict):
                    for key in next_obs:
                        next_obs[key][i] = term[key]
                else:
                    next_obs[i] = term
        model.replay_buffer.add(obs, next_obs, buffer_action, rewards, dones, infos)
        obs = new_obs
    return obs


# ---------------------------------------------------------------------------------------------------- persistence
def _fsync_write(path: Path, data: bytes) -> None:
    with open(path, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def _atomic_text(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    _fsync_write(tmp, text.encode())
    os.replace(tmp, path)


class Run:
    def __init__(self, args: dict, state: dict | None, callbacks=()):
        self.args, self.state0, self.callbacks = args, state, list(callbacks)
        self.out = Path(args["out"])
        self.flag = StopFlag()

    # -- episodes.csv
    def _open_log(self):
        p = self.out / "episodes.csv"
        if self.state0 is None:
            self.ep_f = open(p, "w", newline="")
            self.ep_w = csv.writer(self.ep_f)
            self.ep_w.writerow(EP_COLUMNS)
            self.rows = 0
        else:
            size, want = p.stat().st_size, self.state0["episodes_csv_bytes"]
            if size < want:
                raise SystemExit(f"episodes.csv is shorter ({size} B) than at the save ({want} B): refusing")
            with open(p, "r+b") as f:
                f.truncate(want)
            self.ep_f = open(p, "a", newline="")
            self.ep_w = csv.writer(self.ep_f)
            self.rows = self.state0["episodes_rows"]
            if size > want:
                self.event("truncated_episode_log", removed_bytes=size - want)
        self.ep_f.flush()

    def flush_rows(self):
        for r in self.ledger.pending:
            self.ep_w.writerow(r)
        self.rows += len(self.ledger.pending)
        self.ledger.pending = []
        self.ep_f.flush()

    def event(self, kind: str, **kw):
        rec = {"event": kind, "time": time.time(), "segment": self.segment, **kw}
        with open(self.out / "resume_log.jsonl", "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")

    def wall(self) -> float:
        return time.time() - self.t0

    # -- resume point
    def save(self, status: str) -> Path:
        m, root = self.model, self.out / "resume"
        root.mkdir(parents=True, exist_ok=True)
        self.flush_rows()
        os.fsync(self.ep_f.fileno())
        self.save_seq += 1                                    # unique name: never touches the dir LATEST names
        name = f"ckpt_{m.num_timesteps:010d}_{self.prefill_done:08d}_{self.save_seq:05d}"
        tmp, dst = root / (name + ".tmp"), root / name
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir()
        m.save(str(tmp / "model.zip"))
        if self.args["algo"] == "sac":
            m.save_replay_buffer(str(tmp / "replay_buffer.pkl"))
        _fsync_write(tmp / "rng.pkl", pickle.dumps(get_rng_state(m)))
        st = {"version": STATE_VERSION, "status": status, "algo": self.args["algo"], "phase": self.phase,
              "num_timesteps": int(m.num_timesteps), "n_updates": int(getattr(m, "_n_updates", 0)),
              "prefill_steps_done": self.prefill_steps_done, "prefill_transitions": self.prefill_done,
              "replay_buffer_size": int(m.replay_buffer.size()) if self.args["algo"] == "sac" else None,
              "episodes_csv_bytes": (self.out / "episodes.csv").stat().st_size, "episodes_rows": self.rows,
              "next_seed": self.ledger.next_seeds(), "in_progress_discarded_on_resume": self.ledger.in_progress(),
              "wall_elapsed": self.wall(), "segment": self.segment, "save_seq": self.save_seq,
              "saved_at": time.time()}
        _fsync_write(tmp / "state.json", json.dumps(st, indent=1).encode())
        os.replace(tmp, dst)
        _atomic_text(root / "LATEST", name + "\n")
        old = sorted(p for p in root.glob("ckpt_*") if p.is_dir() and not p.name.endswith(".tmp") and p != dst)
        for p in old[:max(0, len(old) - (self.args["keep"] - 1))]:
            shutil.rmtree(p, ignore_errors=True)
        self.event("save", status=status, dir=name, num_timesteps=st["num_timesteps"],
                   prefill_transitions=self.prefill_done, episodes_rows=self.rows,
                   in_progress=st["in_progress_discarded_on_resume"])
        return dst

    # -- main
    def run(self) -> dict:
        import numpy as np
        import torch as th
        import gymnasium
        import stable_baselines3 as sb3
        from stable_baselines3 import PPO
        from stable_baselines3.common.logger import configure
        import asym_ac  # noqa: F401  (policy classes for load)

        a, st = self.args, self.state0
        self.out.mkdir(parents=True, exist_ok=True)
        first = st["next_seed"] if st else [None] * a["n_envs"]
        if st and len(first) != a["n_envs"]:
            raise SystemExit("n_envs differs from the saved run")
        self.ledger = make_venv(a, first)
        th.set_num_threads(a["torch_threads"])             # after the env (a dummy toy env sets 1 thread)
        if st is None:
            self.segment, self.t0 = 0, time.time()
            self.model = build_model(a, self.ledger)
            self.phase = "prefill" if (a["algo"] == "sac" and a["prefill"] > 0) else "train"
            self.prefill_steps_done, self.save_seq = 0, 0
            versions = {"python": platform.python_version(), "sb3": sb3.__version__, "torch": th.__version__,
                        "gymnasium": gymnasium.__version__, "numpy": np.__version__}
            if a["env"] == "g3":
                import mujoco
                versions["mujoco"] = mujoco.__version__
            cfg = {"args": a, "versions": versions, "torch_threads_learner": th.get_num_threads(),
                   "worker_threads": 1, "started": time.time(), "segments": []}
            if a["algo"] == "ppo":
                cfg["ppo_total_timesteps"] = ppo_budget(a)
                cfg["ppo_note"] = "no replay buffer: B0 pre-fill not collected or used; budget per --ppo-match"
            else:
                cfg["sac"] = {"class": type(self.model).__name__, "ent_coef": self.model.ent_coef,
                              "target_entropy_resolved": float(self.model.target_entropy),
                              "prefill_noise_stream": "[9, seed, vector step]" if a["prefill_sigma"] else None}
            cfg["critic_obs_dim"] = int(self.ledger.observation_space["critic"].shape[0])
        else:
            cfg = json.loads((self.out / "config.json").read_text())
            cfg["args"].update({k: a[k] for k in RESUMABLE_OVERRIDES})
            if a["algo"] == "ppo":
                cfg["ppo_total_timesteps"] = ppo_budget(a)
            self.segment = st["segment"] + 1
            self.t0 = time.time() - st["wall_elapsed"]
            import sac_variants as SV
            algo = SV.sac_class(a["actor_delay"], a["critic_burnin"]) if a["algo"] == "sac" else PPO
            self.model = algo.load(str(Path(st["_dir"]) / "model.zip"), env=self.ledger, device="cpu")
            if a["algo"] == "sac":
                self.model.load_replay_buffer(str(Path(st["_dir"]) / "replay_buffer.pkl"))
                assert self.model.replay_buffer.size() == st["replay_buffer_size"]
            set_rng_state(self.model, pickle.loads((Path(st["_dir"]) / "rng.pkl").read_bytes()))
            assert self.model.num_timesteps == st["num_timesteps"]
            self.phase, self.prefill_steps_done = st["phase"], st["prefill_steps_done"]
            self.save_seq = st["save_seq"]
        n = a["n_envs"]
        self.prefill_done = self.prefill_steps_done * n
        cfg["segments"].append({"segment": self.segment, "started": time.time(),
                                "resumed_from": Path(st["_dir"]).name if st else None,
                                "num_timesteps": int(self.model.num_timesteps)})
        _atomic_text(self.out / "config.json", json.dumps(cfg, indent=1, default=str))
        self.model.set_logger(configure(str(self.out / "sb3_log" / f"seg_{self.segment:03d}"), ["csv"]))
        self._open_log()
        self.ledger.wall_fn = self.wall
        if st:
            self.event("resume", from_dir=Path(st["_dir"]).name, num_timesteps=st["num_timesteps"],
                       skipped_in_progress=st["in_progress_discarded_on_resume"], next_seed=st["next_seed"])
        self.flag.install()
        status = "running"
        try:
            if self.phase == "prefill":
                status = self._prefill()
            if status == "running":
                self.phase = "train"
                status = self._learn()
            if status == "finished":
                self.model.save(str(self.out / "final_model"))
            self.save(status)
        finally:
            self.flag.restore()
            cfg = json.loads((self.out / "config.json").read_text())
            cfg["segments"][-1].update({"ended": time.time(), "status": status,
                                        "num_timesteps": int(self.model.num_timesteps)})
            cfg.update({"prefill_transitions": self.prefill_done, "wall_s": self.wall()})
            if status == "finished":
                cfg["finished"] = time.time()
            _atomic_text(self.out / "config.json", json.dumps(cfg, indent=1, default=str))
            self.ep_f.close()
            try:
                self.ledger.close()
            except Exception as e:  # noqa: BLE001  (workers may already be gone after a signal)
                print(f"[train] env close: {e!r}", flush=True)
        print(f"[train] {status}: {self.model.num_timesteps} timesteps, prefill {self.prefill_done}, "
              f"{self.wall():.0f} s, out {self.out}", flush=True)
        return {"status": status, "num_timesteps": int(self.model.num_timesteps), "prefill": self.prefill_done,
                "out": str(self.out)}

    def _prefill(self) -> str:
        a, n = self.args, self.args["n_envs"]
        total = math.ceil(a["prefill"] / n)
        self.ledger.phase, self.ledger.ts_fn = "prefill", (lambda: 0)
        if self.prefill_steps_done < total:              # no reset when nothing is left (learn() resets anyway)
            obs = self.ledger.reset()
            next_save = (self.prefill_done // a["save_every"] + 1) * a["save_every"]

            def pause_due() -> bool:
                return self.flag.requested or (a["pause_at_prefill"] is not None
                                               and self.prefill_done >= a["pause_at_prefill"])
            if pause_due():
                return "paused"
            while self.prefill_steps_done < total:
                obs = prefill_steps(self.model, self.ledger, obs, 1, a["prefill_sigma"], a["seed"],
                                    self.prefill_steps_done)
                self.prefill_steps_done += 1
                self.prefill_done = self.prefill_steps_done * n
                self.flush_rows()
                if self.prefill_steps_done >= total:
                    break
                if pause_due():
                    return "paused"
                if self.prefill_done >= next_save:
                    self.save("periodic")
                    next_save = (self.prefill_done // a["save_every"] + 1) * a["save_every"]
        self.event("prefill_done", transitions=self.prefill_done)
        return "running"

    def _learn(self) -> str:
        from stable_baselines3.common.callbacks import BaseCallback, CallbackList
        a, m, n = self.args, self.model, self.args["n_envs"]
        sac = a["algo"] == "sac"
        total = a["steps"] if sac else ppo_budget(a)
        chunk = n if sac else a["ppo_n_steps"] * n            # one vector step / one PPO rollout + update
        self.ledger.phase = "train"
        self.ledger.ts_fn = lambda: m.num_timesteps + n       # SB3 increments num_timesteps after env.step
        flag = self.flag

        class StopOnFlag(BaseCallback):                       # PPO only: leave a rollout early on a signal
            aborted = False

            def _on_step(self) -> bool:
                if flag.requested:
                    StopOnFlag.aborted = True
                    return False
                return True

        cbs = ([] if sac else [StopOnFlag()]) + self.callbacks
        next_save = (m.num_timesteps // a["save_every"] + 1) * a["save_every"]
        while m.num_timesteps < total:
            if flag.requested:
                return "paused"
            if a["pause_at"] is not None and m.num_timesteps >= a["pause_at"]:
                return "paused"
            ts0 = m.num_timesteps
            StopOnFlag.aborted = False
            try:
                m.learn(total_timesteps=chunk, callback=CallbackList(list(cbs)), reset_num_timesteps=False,
                        log_interval=4 if sac else 1)
            except Exception as e:  # noqa: BLE001
                if not flag.requested:
                    raise
                self.event("exception_during_signal", error=repr(e), num_timesteps=m.num_timesteps)
                StopOnFlag.aborted = True
                if sac:          # env.step failed before SB3 counted or stored the step; nothing to undo
                    self.ledger.pending, aborted_rows = [], self.ledger.pending
                    if aborted_rows:
                        self.event("discarded_rows", rows=aborted_rows)
                    return "paused"
            if StopOnFlag.aborted and not sac:
                self.event("ppo_rollout_discarded", timesteps_discarded=m.num_timesteps - ts0,
                           episodes_discarded=self.ledger.pending)
                m.num_timesteps = ts0
                self.ledger.pending = []
                return "paused"
            self.flush_rows()
            ts = m.num_timesteps
            if a["ckpt"] and ts // a["ckpt"] > ts0 // a["ckpt"]:
                (self.out / "checkpoints").mkdir(exist_ok=True)
                m.save(str(self.out / "checkpoints" / f"{a['algo']}_{ts}_steps"))
            if (a["pause_at"] is not None and ts >= a["pause_at"]) or flag.requested:
                return "paused"                               # run() writes the resume point
            if ts >= next_save and ts < total:
                self.save("periodic")
                next_save = (ts // a["save_every"] + 1) * a["save_every"]
        return "finished"


def main(argv=None, callbacks=()) -> dict:
    args, state = resolve_args(parse_args(argv))
    return Run(args, state, callbacks).run()


if __name__ == "__main__":
    main()
