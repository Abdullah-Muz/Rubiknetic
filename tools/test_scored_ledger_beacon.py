"""Tests of tools/scored_ledger_beacon.sh with a local bare repository as the remote (no network, no simulation).
Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened. UNTESTED when committed (laptop on
battery, no test run allowed). Needs bash, git and sha256sum (WSL)."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SH = HERE / "scored_ledger_beacon.sh"


def git(*a, cwd=None):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout


@pytest.fixture()
def setup(tmp_path):
    remote, wt, res = tmp_path / "remote.git", tmp_path / "wt", tmp_path / "run" / "results"
    git("init", "-q", "--bare", str(remote))
    git("init", "-q", str(wt))
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        git("config", k, v, cwd=wt)
    git("checkout", "-q", "-b", "g4-scored-evidence", cwd=wt)
    (wt / "README").write_text("evidence\n")
    git("add", "README", cwd=wt)
    git("commit", "-q", "-m", "init", cwd=wt)
    git("remote", "add", "origin", str(remote), cwd=wt)
    git("push", "-q", "origin", "g4-scored-evidence", cwd=wt)
    res.mkdir(parents=True)
    (res / "STARTS.txt").write_text('{"k": 1}\n')
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "powershell.exe").write_text("#!/bin/bash\necho 12345678\n")
    (fake / "powershell.exe").chmod(0o755)
    return {"remote": remote, "wt": wt, "res": res, "stop": tmp_path / "STOP", "hb": tmp_path / "hb.txt",
            "env": {**os.environ, "BEACON_ONCE": "1", "PATH": f"{fake}:{os.environ['PATH']}"}}


def beacon(s, *extra, hb=True):
    a = ["bash", str(SH), str(s["res"]), str(s["wt"]), str(s["stop"]), "0"] + ([str(s["hb"])] if hb else [])
    return subprocess.run(a + list(extra), capture_output=True, text=True, env=s["env"], timeout=60)


def remote_lines(s) -> list[str]:
    return git("show", "g4-scored-evidence:scored_run/LEDGER_BEACON.txt", cwd=s["remote"]).splitlines()


def test_pushes_counts_and_hashes_on_every_change_only(setup):
    s = setup
    assert beacon(s).returncode == 0
    assert len(remote_lines(s)) == 1 and "STARTS.txt 1 " in remote_lines(s)[0] and "LEDGER.txt 0 -" in remote_lines(s)[0]
    assert beacon(s).returncode == 0 and len(remote_lines(s)) == 1                 # unchanged: nothing new
    (s["res"] / "LEDGER.txt").write_text('{"exp": "G4-1", "tid": "s33000"}\n')
    assert beacon(s).returncode == 0 and len(remote_lines(s)) == 2 and "LEDGER.txt 1 " in remote_lines(s)[1]
    assert "s33000" not in "\n".join(remote_lines(s))                               # hashes and counts only
    assert s["hb"].read_text().count("windows_free_kb 12345678") == 3


def test_a_failed_push_is_retried(setup):
    s = setup
    os.rename(s["remote"], str(s["remote"]) + ".away")
    r = beacon(s)
    assert r.returncode == 0 and "push failed" in r.stderr
    os.rename(str(s["remote"]) + ".away", s["remote"])
    assert beacon(s).returncode == 0 and len(remote_lines(s)) == 1


def test_refuses_another_branch_and_never_writes_the_results(setup):
    s = setup
    before = {p: p.read_bytes() for p in s["res"].rglob("*")}
    git("checkout", "-q", "-b", "main", cwd=s["wt"])
    r = beacon(s)
    assert r.returncode == 2 and "REFUSED" in r.stderr
    git("checkout", "-q", "g4-scored-evidence", cwd=s["wt"])
    beacon(s, hb=False)
    assert {p: p.read_bytes() for p in s["res"].rglob("*")} == before


def test_ends_when_the_stop_file_exists(setup):
    s = setup
    s["stop"].write_text("done\n")
    env = {**s["env"], "BEACON_ONCE": "0"}
    r = subprocess.run(["bash", str(SH), str(s["res"]), str(s["wt"]), str(s["stop"]), "0"], capture_output=True,
                       text=True, env=env, timeout=60)
    assert r.returncode == 0 and "beacon ended" in r.stdout
