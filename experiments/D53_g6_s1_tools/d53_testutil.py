"""D53 TEST SUPPORT (not a test module): throwaway git repositories, a synthetic D42 record, static parses.

No MuJoCo; no simulation. Throwaway repositories are created with the git of the test process (WSL git) in pytest's
temporary folder, never in a checkout. The synthetic record is a committed D10 record (read-only) with the D42 fields
added by hand; it is labelled SYNTHETIC and never written to the repository.
"""
from __future__ import annotations

import ast
import copy
import json
import math
import subprocess
from pathlib import Path

import d53_common as C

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
    the decision log with a G4 sign-off row P-900 quoting commit 1 (+ extra rows). Returns {root, freeze, git}."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    write(root, G4F.RUN_REL, RUN_SRC)
    write(root, "a/x.py", "X = 1\n")
    write(root, "pkg/m.py", "M = 1\n")
    write(root, "other.txt", "not frozen\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "freeze")
    freeze = git(root, "rev-parse", "HEAD")
    write(root, "docs/DECISION_LOG.md", "# log\n\n| ID | Decision |\n|---|---|\n"
          f"| P-900 | **G4 signed off; freeze commit {freeze[:10]}** (test row) |\n{extra_log_rows}")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "sign-off row")
    return {"root": root, "freeze": freeze, "git": G4F.git_runner(root)}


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


def synthetic_d42_record(tid: str = "s28145") -> dict:
    """SYNTHETIC: a committed D10 record (complete plan) with the D42 fields a current-executor record carries:
    carry_logs per executed carry op (start guard ok, its C1 / C2 phases, rule not fired), the carry rule in each C2
    phase, a start guard in each A receive's handoff log, and the registered D42 online_rules values."""
    import d49_readonly as RO
    crit = RO.criteria()
    rec = copy.deepcopy(json.loads((D10_RECORDS / f"{tid}.json").read_text(encoding="utf-8")))
    guard = {"shift_rad": [0.0, 2 * math.pi * 0], "shifted": False, "start_dev_rad": 0.01, "joint": "A7", "ok": True}
    kinds = crit.op_kinds(rec)
    c1 = [k for k in rec["phases"] if k.split("#")[0] == crit.CARRY_PHASES[0]]
    c2 = [k for k in rec["phases"] if k.split("#")[0] == crit.CARRY_PHASES[1]]
    carry_ops = [i for i, k in enumerate(kinds) if k == "carry"]
    assert len(carry_ops) == len(c1) == len(c2)
    rec["carry_logs"] = {}
    for i, a, b in zip(carry_ops, c1, c2):
        rec["carry_logs"][str(i)] = {"start_guard": dict(guard), "phases": [a, b], "fired": None}
        rec["phases"][b]["carry_rule"] = {"fired": None, "dF_max_N": 1.0, "track_max_mm": 1.0}
    hn = crit.handoff_numbers(rec)
    for i, k in enumerate(kinds):
        if k == "a_receive":
            rec["handoff_logs"][str(hn[i])]["start_guard"] = dict(guard)
    rec["online_rules"].update({k: copy.deepcopy(v) for k, v in crit.D42_ONLINE_RULES.items()})
    return rec
