"""D81: the finished rounds keep their verdicts. Every record of D10, PR2, PR3, PR4 and the five planned-fault tours (D3F) is judged
by both judges as they are here and as they stood at the freeze (git show <commit>); anything that differs is printed. Reads only.

    python -B experiments/D81_longer_look/verdicts_same.py --old caa08d32
"""
import argparse
import json
import subprocess
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tests"), str(REPO / "experiments/E9_scored_g4"), str(REPO / "tools"), str(REPO / "src")]
import criteria as C  # noqa: E402
import verify_g4 as V  # noqa: E402

E9 = REPO / "experiments/E9_scored_g4"
ROUNDS = {"pilot_d10": "D10", "pilot_r2": "PR2", "pilot_r3": "PR3", "pilot_r4": "PR4", "fault_smoke_d3": "D3F"}


def old(commit, name, path):
    text = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(REPO), "show", f"{commit}:{path}"], capture_output=True, check=True).stdout.decode("utf-8")
    m = types.ModuleType(name)
    m.__file__ = str(REPO / path)
    sys.modules[name] = m
    exec(compile(text, m.__file__, "exec"), m.__dict__)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    commit = ap.parse_args().old
    oC, oV = old(commit, "old_criteria", "experiments/E9_scored_g4/criteria.py"), old(commit, "old_verify", "tools/verify_g4.py")
    import aim_check as CHECK
    n = bad = 0
    for folder, exp in ROUNDS.items():
        res = E9 / folder / "run/results"
        man = json.loads((res / "MANIFEST.json").read_bytes())
        for t in man["trials"]:
            p = res / exp / f"{t['tid']}.json"
            if not p.is_file():
                print("not here:", p)
                continue
            rec, plan, seen = json.loads(p.read_bytes()), REPO / t["plan"], []
            for c, v in ((C, V), (oC, oV)):
                aims = CHECK.expected_of_file(plan) if exp in ("PR4", "D3F") and plan.is_file() else None
                a = c.evaluate_record(rec, draw_seed=t.get("draw_seed"), expected_moves=t.get("sequence"), aim_angles=aims, exp=exp)
                b = v.judge_record(rec, t, "smoke", None, v.aim_of_trial(REPO, t))
                seen.append((a["pass"], a["failures"], json.dumps(b, sort_keys=True, default=str)))
            n += 1
            if seen[0] != seen[1]:
                bad += 1
                print("DIFFERENT:", exp, t["tid"], [s[0] for s in seen], [x for x in seen[0][1] if x not in seen[1][1]][:3])
    print(n, "records judged twice by both judges;", bad, "differ")
    return 1 if bad or not n else 0


if __name__ == "__main__":
    sys.exit(main())
