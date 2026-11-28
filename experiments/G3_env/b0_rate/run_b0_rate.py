"""G3 step 3 (UNSCORED; pilot seeds 50000-50999): B0's failure rate in the P-148 episode format (3 U-family moves,
misalignment +-3..6 deg, start screening), and environment throughput with 1, 4 and 8 parallel environments.

Each episode runs `g3_env.py --mode eval --policy zero` in its own process (one environment per process).
Usage (WSL, repo root): ~/.venvs/rubiknetic/bin/python experiments/G3_env/b0_rate/run_b0_rate.py --out DIR
"""
import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = HERE.parent / "env" / "g3_env.py"


def episode(seed: int, out: Path) -> dict:
    f = out / f"ep_{seed}.json"
    if not f.exists():
        t0 = time.time()
        p = subprocess.run([sys.executable, str(ENV), "--seed", str(seed), "--mode", "eval", "--policy", "zero",
                            "--block", "pilot", "--out", str(f)], capture_output=True, text=True)
        if p.returncode != 0:
            return {"seed": seed, "error": p.stderr[-2000:]}
    d = json.loads(f.read_text())
    return d


def batch(seeds, n_par, out):
    t0 = time.time()
    with ThreadPoolExecutor(n_par) as ex:
        res = list(ex.map(lambda s: episode(s, out), seeds))
    return res, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=40)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    summary = {}
    # throughput: 1, 4, 8 parallel environments (distinct seeds; these episodes also count toward the B0 rate)
    for n_par, seeds in ((1, [50000]), (4, list(range(50001, 50005))), (8, list(range(50005, 50005 + a.n - 5)))):
        res, wall = batch(seeds, n_par, a.out)
        dec = sum(r.get("info", {}).get("decisions", 0) for r in res if "info" in r)
        summary[f"par{n_par}"] = {"episodes": len(seeds), "wall_s": wall, "decisions": dec,
                                  "decisions_per_s": dec / wall if wall else None}
        print(n_par, summary[f"par{n_par}"], flush=True)
    eps = [json.loads(f.read_text()) for f in sorted(a.out.glob("ep_*.json"))]
    done = [e for e in eps if "info" in e and "g2_pass" in e.get("info", {})]
    void = [e for e in eps if e.get("void_start")]
    summary["b0"] = {"episodes": len(eps), "scored": len(done), "void_starts": len(void),
                     "g2_pass": sum(e["info"]["g2_pass"] for e in done),
                     "fail_reasons": {e["seed"]: e["info"]["fail_reasons"][:3] for e in done if not e["info"]["g2_pass"]},
                     "by_mis_bound": [(round(e["episode_spec"]["mis_bound_deg"], 2), e["info"]["g2_pass"]) for e in done]}
    (a.out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary["b0"], indent=1))


if __name__ == "__main__":
    main()
