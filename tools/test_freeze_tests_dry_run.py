"""Tests of tools/freeze_tests.sh --dry-run's exit code in a fake repository (freeze rehearsal 2026-12-19, W9: the dry
run exited 0 with a [MISSING] precondition, so it was no precondition gate). The script is copied into tmp_path with a
stand-in tools/freeze_groups.py (prints a fixed `list` JSON and `collect` summaries); no pytest collection of the real
tests, no MuJoCo, nothing outside tmp_path is written. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf tools/test_freeze_tests_dry_run.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "freeze_tests.sh"

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="bash script; WSL/Linux")

STANDIN = """import json, sys
cmd = sys.argv[1]
if cmd == "list":
    print(json.dumps({"groups": {"G1": ["tests/test_scored_m7.py"], "G2": ["tests/test_scored_g2.py"],
                                 "G3": ["tests/test_g3_a.py"], "REST": ["tests/test_x.py"], "PLANS": ["tests/test_y.py"],
                                 "OFFLINE": ["tests/test_z.py"]},
                      "env_reads": [], "unknown_env": {}, "partition_problems": [], "outside_testpaths": [],
                      "preconditions": json.load(open(__file__.replace("freeze_groups.py", "pre.json")))}))
elif cmd == "collect":
    print(f"FREEZE_SUMMARY group {sys.argv[2]}: collected 1, errors 0, skipped 0, blocked model builds 0")
"""


def _repo(tmp_path: Path, pre: dict) -> Path:
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    shutil.copy(SCRIPT, repo / "tools" / "freeze_tests.sh")
    (repo / "tools" / "freeze_groups.py").write_text(STANDIN, encoding="utf-8")
    (repo / "tools" / "pre.json").write_text(json.dumps(pre), encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def _dry(tmp_path: Path, repo: Path):
    return subprocess.run(["bash", str(repo / "tools" / "freeze_tests.sh"), "--dry-run", "--log-dir",
                           str(tmp_path / "logs")], capture_output=True, text=True, timeout=120,
                          env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "RUBIKNETIC_PY": sys.executable},
                          stdin=subprocess.DEVNULL)


def test_dry_run_passes_with_every_precondition_ok(tmp_path):
    r = _dry(tmp_path, _repo(tmp_path, {"robot model": True, "magnet tables": True}))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "[ok] magnet tables" in r.stdout and "DRY RUN done" in r.stdout and "PRECONDITION MISSING" not in r.stdout


def test_dry_run_fails_on_a_missing_precondition(tmp_path):
    r = _dry(tmp_path, _repo(tmp_path, {"robot model": True, "magnet tables": False}))
    assert r.returncode == 1, r.stdout + r.stderr
    assert "[MISSING] magnet tables" in r.stdout
    assert "DRY RUN: FAIL (PRECONDITION MISSING: magnet tables" in r.stdout
    assert "group REST: collected 1" in r.stdout                  # the collection is still run and reported
