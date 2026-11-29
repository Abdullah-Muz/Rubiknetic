"""Times two consecutive train-mode episodes (zero actions): the second reset should be near-instant (prefetch)."""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import g3_env as E

env = E.G3Env(mode="train", seed_block="dev", seeds=[29900, 29902, 29903, 29904])
out = []
for ep in range(2):
    t = time.time()
    obs, info = env.reset()
    t_reset = time.time() - t
    n, done, t = 0, False, time.time()
    while not done:
        obs, r, term, trunc, info = env.step(np.zeros(6))
        n += 1
        done = term or trunc
    out.append({"episode": ep, "seed": env.episode_info.get("seed"), "reset_s": round(t_reset, 1),
                "episode_s": round(time.time() - t, 1), "decisions": n, "g2_pass": info.get("g2_pass"),
                "early": info.get("early_terminal"), "voids_so_far": len(env.void_log)})
    print(out[-1], flush=True)
env.close()
