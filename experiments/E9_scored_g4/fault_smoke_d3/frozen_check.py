"""D-3 flies the frozen code, and the robot in it is the one of practice round 4. Read-only git; standard library only; run.py is read as text.

  python -B frozen_check.py --freeze COMMIT [--head HEAD]        exit 0 in order, 1 refused, 2 error

Four comparisons (P-290: freeze, then D-3; P-210 (2), P-287, P-288: round 4 is the round of record):
  1. freeze commit -> HEAD: no path of run.py FROZEN_PATHS differs, FROZEN is True at both, the freeze commit is an ancestor of HEAD, the two lists are the same;
  2. round 4's launch commit -> HEAD: no path that moves the robot differs (tools/post_pilot_check.py CONTROLLER_PATHS);
  3. freeze commit -> HEAD: nor does what judges or reports without being a frozen path (JUDGING);
  4. round 4's manifest -> this computer: the same versions of Python, MuJoCo, NumPy and SciPy (run.py compares them only between two starts of one run).
STRICTER THAN DECIDED: P-201 (1) fixed this check to option B, the controller paths only (number 2 here), and P-290 did not change that. Option A was left out then because it would have refused the scoring fixes still to be merged; compared with the freeze commit that reason
is gone. Whether numbers 1, 3 and 4 stay is question 7 of D3_READINGS_BEFORE_RUN.md. They can only refuse more, never let more through.
Not checked: whether the freeze itself changed the judges rightly (that is the freeze's own review); it is printed how many frozen paths differ from round 4.
"""
from __future__ import annotations

import argparse
import ast
import importlib.metadata
import importlib.util
import json
import platform
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
RUN_PY = "experiments/E9_scored_g4/run.py"
CONTROLLERS = "tools/post_pilot_check.py"
PR4_LAUNCH = "15f7ade005b271921b171b90ddaba53b8ac4451c"                      # pilot_r4/logs/HEAD_at_launch.txt (a test compares them)

JUDGING = ("tools/verify_g4.py", "tools/verify_g1.py", "tools/g4_criteria_dump.py", "tools/post_pr3_lib.py", ":(glob)experiments/D36_pilot_report/*.py")      # verify_g1.py: read guard and git helpers of the other two
FLOWN_WITH = REPO / "experiments/E9_scored_g4/pilot_r4/run/results/MANIFEST.json"


def versions(manifest: Path = FLOWN_WITH, here: dict | None = None) -> list:
    """Differences between round 4's versions and those of the Python that runs this (the one that flies)."""
    then = json.loads(manifest.read_bytes())["environment"]
    here = {"python": platform.python_version(), **{m: importlib.metadata.version(m) for m in ("mujoco", "numpy", "scipy")}} if here is None else here
    return [f"{k} is {v} here, round 4 flew with {then.get(k)}" for k, v in here.items() if then.get(k) != v]


def constant(source: str, name: str):
    for n in ast.parse(source).body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == name for t in n.targets):
            return ast.literal_eval(n.value)
    raise ValueError(f"no {name} in the source")


def controller_paths(repo: Path) -> tuple:
    spec = importlib.util.spec_from_file_location("_d3_post_pilot_check", repo / CONTROLLERS)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return tuple(m.CONTROLLER_PATHS)


def under(path: str, entries) -> bool:
    return any(path == e or path.startswith(e.rstrip("/") + "/") for e in entries)


def git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *a], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(a[:3])}: {r.stderr.strip()[:300]}")
    return r.stdout


def problems(repo: Path, freeze: str, head: str, base: str = PR4_LAUNCH) -> tuple[list, str]:
    now, then = (git(repo, "show", f"{c}:{RUN_PY}") for c in (head, freeze))
    paths, controllers, bad = constant(now, "FROZEN_PATHS"), controller_paths(repo), []
    if constant(then, "FROZEN") is not True:
        bad.append(f"{freeze} is not a freeze: FROZEN is not True in {RUN_PY} there (P-290: the freeze comes before D-3)")
    if constant(now, "FROZEN") is not True:
        bad.append(f"FROZEN is not True in {RUN_PY} at {head}")
    if constant(then, "FROZEN_PATHS") != paths:
        bad.append("the list of frozen paths is not the one of the freeze")
    for c, what in ((freeze, "the freeze commit"), (base, "round 4's launch commit")):
        if git(repo, "merge-base", c, head).strip() != git(repo, "rev-parse", f"{c}^{{commit}}").strip():
            bad.append(f"{what} {c[:12]} is not in the history of {head}")
    changed = lambda c, ps: [x for x in git(repo, "diff", "--name-only", c, head, "--", *ps).splitlines() if x]  # noqa: E731
    bad += [f"frozen path changed since the freeze: {x}" for x in changed(freeze, paths)]
    bad += [f"a judge or report changed since the freeze: {x}" for x in changed(freeze, JUDGING)]
    bad += [f"changed since round 4 has flown (P-210 (2): the round would no longer stand for this robot): {x}" for x in changed(base, controllers)]
    bad += [f"moves the robot, but is not a frozen path: {c}" for c in controllers if not under(c, paths)]
    since = changed(base, paths)
    return bad, f"{len(paths)} frozen paths as at the freeze {freeze[:12]}; {len(controllers)} entries that move the robot as in round 4; {len(since)} other frozen paths differ from round 4 (the freeze's own changes)"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--freeze", required=True)
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--repo", type=Path, default=REPO)
    ap.add_argument("--base", default=PR4_LAUNCH, help="tests only")
    a = ap.parse_args(argv)
    try:
        bad, told = problems(a.repo, a.freeze, a.head, a.base)
        bad += versions()
    except Exception as e:  # noqa: BLE001 -- whatever cannot be read is never "in order"
        print(f"frozen_check: ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    if bad:
        print("REFUSED:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    print("frozen_check: " + told)
    return 0


if __name__ == "__main__":
    sys.exit(main())
