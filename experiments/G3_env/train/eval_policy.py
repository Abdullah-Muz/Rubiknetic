"""Evaluate a trained G3 policy (UNSCORED pilot use) on given start seeds, one episode per spawned process.

The episode runs `G3Env(mode="eval")` (never stops early; G2's full record and classification exist for every
start). The deterministic actor of a saved SB3 model chooses the action; the critic input is filled with NaN, which
the actor provably ignores (deps_probe/test_asym_ac.py). Results are comparable seed by seed with
`../b0_rate/results/ep_*.json` (B0 on the same pilot seeds).
Diagnostics (P-154): `--tail spec|zero|p6ramp` sets what the residual does after the roll (default "spec", P-146 D2);
`--gauss SIGMA` replaces the model by i.i.d. exploration-like noise a = tanh(N(0, SIGMA^2)) per component and
decision (SAC's squashed Gaussian with zero mean; stream [8, seed]), with no learning (X2).
Records (pilot 2, X1 report proposal 3): every ep_*.json also holds the action of every decision ("actions", as sent
to the environment), G2's full per-move list ("g2_per_move": every number and ok_* flag of rec["per_move"]), G2's
trial totals ("g2_trial"), the hook's per-move flags ("move_flags") and, if the hook and G2's record disagree,
"harness_flag_mismatch" (a harness error; counted in summary.json). A model trained with the critic context
(critic_context=True) is detected from its critic observation size and evaluated in an environment with the same
critic layout (the actor never reads it).
Usage (WSL, repo root):
  OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python experiments/G3_env/train/eval_policy.py --model DIR/final_model.zip \
      --seeds 50000 50039 --block pilot --n-par 8 --out EVALDIR
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def one(model_path: str | None, seed: int, block: str, out: Path, tail: str = "spec", gauss: float | None = None) -> None:
    sys.path.insert(0, str(HERE.parent / "env"))
    sys.path.insert(0, str(HERE.parent / "deps_probe"))
    import numpy as np
    import torch
    torch.set_num_threads(1)
    from stable_baselines3 import SAC, PPO
    import asym_ac  # noqa: F401  (the policy classes must be importable to load the model)
    import g3_env as E
    critic_context = False
    if gauss is None:
        algo = PPO if "ppo" in Path(model_path).name.lower() else SAC
        model = algo.load(model_path, device="cpu")
        cdim = int(model.observation_space["critic"].shape[0])
        assert cdim in (E.CRITIC_DIM, E.CRITIC_DIM + E.CONTEXT_DIM), f"unknown critic size {cdim}"
        critic_context = cdim == E.CRITIC_DIM + E.CONTEXT_DIM
    else:
        rng = np.random.default_rng([8, int(seed)])
    env = E.G3Env(mode="eval", seed_block=block, tail=tail, critic_context=critic_context)
    t0 = time.time()
    res = {"seed": seed, "model": model_path, "gauss_sigma": gauss, "tail": tail, "critic_context": critic_context,
           "rewards": [], "actions": []}
    try:
        obs, _ = env.reset(options={"start_seed": seed})
        done = False
        while not done:
            if gauss is None:
                o = {"actor": obs["actor"], "critic": np.full_like(obs["critic"], np.nan)}
                act, _ = model.predict(o, deterministic=True)
            else:
                act = np.tanh(rng.normal(0.0, gauss, 6)).astype(np.float32)
            res["actions"].append(np.asarray(act, np.float64).reshape(6).tolist())
            obs, r, term, trunc, info = env.step(act)
            res["rewards"].append(float(r))
            done = term or trunc
        info = dict(info)
        for k in ("g2_per_move", "g2_trial", "move_flags", "harness_flag_mismatch"):
            if k in info:
                res[k] = info.pop(k)
        res.update({"terminated": term, "truncated": trunc, "info": info})
    except E.VoidStart as e:
        res["void_start"] = str(e)
    finally:
        env.close()
    res["episode_spec"] = E.G3Env.episode_spec(seed)
    res["wall_s"] = time.time() - t0
    out.write_text(json.dumps(res, indent=1, default=str))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--gauss", type=float, help="no model: tanh(N(0, sigma^2)) residual noise (P-154 X2)")
    ap.add_argument("--tail", default="spec", choices=("spec", "zero", "p6ramp"))
    ap.add_argument("--seeds", type=int, nargs=2, required=True)
    ap.add_argument("--block", default="pilot")
    ap.add_argument("--n-par", type=int, default=8)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--one", type=int, help=argparse.SUPPRESS)
    a = ap.parse_args()
    assert (a.model is None) != (a.gauss is None), "give exactly one of --model / --gauss"
    a.out.mkdir(parents=True, exist_ok=True)
    if a.one is not None:
        one(a.model, a.one, a.block, a.out / f"ep_{a.one}.json", a.tail, a.gauss)
        return

    def run(seed):
        f = a.out / f"ep_{seed}.json"
        if not f.exists():
            src = ["--model", a.model] if a.model is not None else ["--gauss", str(a.gauss)]
            subprocess.run([sys.executable, __file__, *src, "--tail", a.tail, "--seeds", "0", "0", "--block", a.block,
                            "--out", str(a.out), "--one", str(seed)], capture_output=True, text=True)
        return json.loads(f.read_text()) if f.exists() else {"seed": seed, "error": True}
    with ThreadPoolExecutor(a.n_par) as ex:
        res = list(ex.map(run, range(a.seeds[0], a.seeds[1] + 1)))
    done = [r for r in res if "g2_pass" in r.get("info", {})]
    summ = {"model": a.model, "gauss_sigma": a.gauss, "tail": a.tail, "episodes": len(res), "scored": len(done), "void": sum(1 for r in res if r.get("void_start")),
            "errors": [r["seed"] for r in res if r.get("error")], "g2_pass": sum(r["info"]["g2_pass"] for r in done),
            "fail_seeds": [r["seed"] for r in done if not r["info"]["g2_pass"]],
            "harness_flag_mismatch_seeds": [r["seed"] for r in res if r.get("harness_flag_mismatch")]}
    (a.out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
