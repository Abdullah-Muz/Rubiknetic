"""Dev-seed summary (UNSCORED, P-160 dev seeds 50300-50499): per arm tag, the G3 void status of each start computed
with the real screening functions (trials._contact_reasons("start", ..., cube_stand=False) + trials._pre_t0_reasons,
as fresh_check/fresh_run.void_reasons), t0 offset vs B0 (paired, world x/y/z), distance from nominal, stand-drop
shift and delta0. Full-episode tags also get pass counts over non-void starts.
Usage (WSL venv): python devsum.py PREFIX ARM [ARM ...]   e.g.  python devsum.py t0 base cage pre1
"""
import glob
import json
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sq_run as SQR  # noqa: E402

TR = SQR.TR


def void_reasons(r: dict) -> list[str]:
    start = {**r["start"], "contacts": r.get("start_contacts") or {}}
    return TR._contact_reasons("start", start["contacts"], cube_stand=False) + TR._pre_t0_reasons(start)


def load(prefix: str, arm: str) -> dict[int, dict]:
    return {int(f.rsplit("_", 1)[1][:-5]): json.load(open(f)) for f in glob.glob(str(HERE / f"runs/{prefix}_{arm}_5*.json"))}


def main() -> None:
    prefix, arms = sys.argv[1], sys.argv[2:]
    R = {a: load(prefix, a) for a in arms}
    base = R.get("base", {})
    for a in arms:
        X = R[a]
        if not X:
            print(a, "no records")
            continue
        V = {s: void_reasons(r) for s, r in X.items()}
        nv = [s for s in X if not V[s]]
        drop = [X[s]["start"]["stand_drop_shift_mm"] for s in X]
        nom = [X[s]["start"]["core_offset_from_nominal_mm"] for s in X]
        line = (f"{a:7s} n {len(X):2d} void {len(X) - len(nv):2d} | drop shift med {st.median(drop):.2f} max {max(drop):.2f}"
                f" | from nominal med {st.median(nom):.2f} max {max(nom):.2f}"
                f" | delta0 med {st.median(X[s]['delta0_t0_deg'] for s in X):.2f} max {max(X[s]['delta0_t0_deg'] for s in X):.2f}")
        if a != "base" and base:
            k = sorted(set(X) & set(base))
            dv = [st.median(X[s]["core_offset_world_mm"][i] - base[s]["core_offset_world_mm"][i] for s in k) for i in range(3)]
            # core_offset_world_mm is measured when sq_run.t0_metrics runs: at t0 with --t0only, after the last move otherwise
            when = "end" if any(X[s]["pass"] is not None for s in X) else "t0"
            line += f" | vs B0 at {when} med x %+.2f y %+.2f z %+.2f" % tuple(dv)
        if any(X[s]["pass"] is not None for s in X):
            p = [s for s in nv if X[s]["pass"]]
            line += f" | pass {len(p)}/{len(nv)} non-void"
        print(line)
        for s in sorted(X):
            if V[s]:
                print(f"    void {s}: {V[s]}")
            elif X[s]["pass"] is False:
                print(f"    fail {s}: {X[s]['fail_reasons']}")
    if len(arms) >= 2 and all(any(R[a][s]["pass"] is not None for s in R[a]) for a in arms if R[a]):
        a0 = arms[0]
        for a in arms[1:]:
            k = [s for s in sorted(set(R[a0]) & set(R[a])) if not void_reasons(R[a0][s]) and not void_reasons(R[a][s])]
            fx = [s for s in k if not R[a0][s]["pass"] and R[a][s]["pass"]]
            br = [s for s in k if R[a0][s]["pass"] and not R[a][s]["pass"]]
            print(f"paired {a0} vs {a}: n {len(k)}, fixed {fx}, broken {br}")


if __name__ == "__main__":
    main()
