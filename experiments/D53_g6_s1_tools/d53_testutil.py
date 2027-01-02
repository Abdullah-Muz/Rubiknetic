"""D53 TEST SUPPORT (not a test module): throwaway git repositories, records of today's and of older robots, static parses.

No MuJoCo; no simulation. Throwaway repositories are created with the git of the test process (WSL git) in pytest's
temporary folder, never in a checkout. A record of today's robot is a committed record of round 4 (read-only); one of
an older robot is the same record without the fields that came later. Neither is written to the repository.
"""
from __future__ import annotations

import ast
import json
import subprocess
from pathlib import Path

import d53_common as C

import practice_round as PR

from rubiknetic.g6 import g4_freeze as G4F

D10_RECORDS = C.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
FAKE_SEQ_TOUR_DIR = C.HERE / "fake_seq_tour"
RUN_SRC = '''"""FAKE run.py of a throwaway repository (D53 tests)."""
FROZEN_PATHS = [
    "experiments/E9_scored_g4/run.py",
    "a/x.py",
    "pkg",
]
'''
# the made-up practice round of that repository: its versions and its two robot files
ROUND_ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake"}
ROUND_FILES = {"robot/model.xml": "1" * 64, "robot/table.npz": "2" * 64}
RUN_SRC += f"PILOT_ENVIRONMENT = {ROUND_ENV!r}\nPILOT_SHAPES = {PR.checksum(ROUND_FILES)!r}\n"
ROUND_MANIFEST = {"environment": {**ROUND_ENV, "cpu": "another one"}, "artifacts": {**ROUND_FILES, "plans/a.json": "3" * 64}, "trials": [{"plan": "plans/a.json"}]}


def git(root, *args, check=True) -> str:
    p = subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {args}: {p.stderr}")
    return p.stdout.strip()


def write(root: Path, rel: str, text: str) -> Path:
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def freeze_repo(root: Path, extra_log_rows: str = "") -> dict:
    """A throwaway repository: commit 1 = the 'G4 freeze' (fake run.py + frozen files + a non-frozen file); commit 2 =
    the decision log with a G4 sign-off row P-900 in the format P7 requires (``signoff_row``) (+ extra rows).
    Returns {root, freeze, git}."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    write(root, G4F.RUN_REL, RUN_SRC)
    write(root, PR.MANIFEST, json.dumps(ROUND_MANIFEST))
    write(root, "a/x.py", "X = 1\n")
    write(root, "pkg/m.py", "M = 1\n")
    write(root, "other.txt", "not frozen\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "freeze")
    freeze = git(root, "rev-parse", "HEAD")
    write(root, "docs/DECISION_LOG.md", "# log\n\n| ID | Decision |\n|---|---|\n"
          f"{signoff_row('P-900', freeze)}\n{extra_log_rows}")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "sign-off row")
    return {"root": root, "freeze": freeze, "git": G4F.git_runner(root)}


def signoff_row(pid: str, commit: str) -> str:
    """A G4 sign-off row in the one agreed text (g4_freeze.SIGNOFF_TEXT)."""
    return (f"| {pid} | **G4 signed off; freeze commit {commit}.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), with the "
            "limitations of the G4 report | **APPROVED (USER DECISION 2027-01-01)** |")


def approval_row(pid: str, list_sha256: str, what: str = "G6 S1 Part 2 machine time approved") -> str:
    """A G6 real-start approval row as real_start S2 requires it (review D53-H1): G6, 'approved', the list hash."""
    return f"| {pid} | **{what} (test row); registered list {list_sha256}** | **APPROVED (USER DECISION 2027-01-01)** |"


def module_constants(path: Path) -> dict:
    out = {}
    for node in ast.parse(Path(path).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return out


def function_params(path: Path, name: str) -> list[str]:
    for node in ast.parse(Path(path).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            a = node.args
            return [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs]
    raise KeyError(name)


def todays_record(tid: str = "s28145") -> dict:
    """A tour of today's robot (round 4): the fixture tour of that name (D49 ``g6_fake_executor``, THE NAMES)."""
    import g6_fake_executor as F
    return F.fixture_record(tid)


# what an older robot did not write, by round: (record fields, online_rules)
LATER_FIELDS = {"PR3": (("aim", "turn_places"), ("A7d_fingers", "aim")),
                "D10": (("aim", "turn_places", "carry_logs"), ("A7d_fingers", "aim", "carry_loss", "start_guard_rad", "a_empty_mm"))}


def older_robot(rec: dict, round_: str) -> dict:
    """MADE UP: ``rec`` as the robot of round "PR3" (before aiming) or "D10" (before D42 as well) would have written it."""
    fields, rules = LATER_FIELDS[round_]
    r = {k: v for k, v in rec.items() if k not in fields}
    r["online_rules"] = {k: v for k, v in rec["online_rules"].items() if k not in rules}
    return r
