"""Tests of tools/scored_ledger_beacon.sh and tools/check_ledger_beacon.py with a local bare repository as the remote
(no network, no simulation). Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened; revised
after the closure check of the crash-rule review (question 4: fixed push times, sealed notes, a heartbeat a stuck push
cannot stop). Results: FREEZE_COMMIT_EDITS.md section 2.10 (a local throwaway remote only). Needs bash, git and
sha256sum (WSL)."""
from __future__ import annotations

import hashlib
import importlib.util
import os
import subprocess
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SH = HERE / "scored_ledger_beacon.sh"
_spec = importlib.util.spec_from_file_location("check_ledger_beacon", HERE / "check_ledger_beacon.py")
CB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CB)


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
    (tmp_path / "ev").mkdir()
    return {"remote": remote, "wt": wt, "res": res, "stop": tmp_path / "STOP", "hb": tmp_path / "ev" / "hb.txt",
            "secret": tmp_path / "ev" / "SECRET", "bin": fake, "tmp": tmp_path,
            "env": {**os.environ, "BEACON_ONCE": "1", "PATH": f"{fake}:{os.environ['PATH']}"}}


def beacon(s, every="10800", hb=True, env=None, timeout=60):
    a = ["bash", str(SH), str(s["res"]), str(s["wt"]), str(s["stop"]), str(s["secret"]), every]
    return subprocess.run(a + ([str(s["hb"])] if hb else []), capture_output=True, text=True,
                          env=env or s["env"], timeout=timeout)


def remote_lines(s) -> list[str]:
    return git("show", "g4-scored-evidence:scored_run/LEDGER_BEACON.txt", cwd=s["remote"]).splitlines()


def verify(s):
    return CB.check(s["res"], s["wt"] / "scored_run" / "LEDGER_BEACON.txt", s["secret"].read_text().strip())


def test_every_note_is_sealed_and_shows_neither_counts_nor_changes(setup):
    s = setup
    assert beacon(s).returncode == 0
    time.sleep(1.1)                                                         # fixed times are seconds apart
    assert beacon(s).returncode == 0                                        # nothing changed between the two
    r = remote_lines(s)
    assert len(r) == 2 and r[0].split()[1] != r[1].split()[1]              # an unchanged state still seals anew
    starts_sha = hashlib.sha256(s["res"].joinpath("STARTS.txt").read_bytes()).hexdigest()
    assert all(len(x.split()) == 2 for x in r) and "STARTS" not in "\n".join(r) and starts_sha not in "\n".join(r)
    assert s["secret"].stat().st_mode & 0o077 == 0
    assert s["secret"].read_text().strip() not in git("log", "-p", "--all", cwd=s["remote"])
    assert s["hb"].read_text().count("windows_free_kb 12345678") == 2


def test_the_verifier_accepts_appends_and_finds_a_removed_line(setup):
    s = setup
    beacon(s)
    time.sleep(1.1)
    led = s["res"] / "LEDGER.txt"
    led.write_text('{"exp": "G4-1", "tid": "s33000"}\n{"exp": "G4-1", "tid": "s3')       # mid-write: half a line
    beacon(s)
    time.sleep(1.1)
    led.write_text('{"exp": "G4-1", "tid": "s33000"}\n{"exp": "G4-1", "tid": "s33001"}\n')
    beacon(s)
    rc, out, final = verify(s)
    assert rc == 0 and [(x["starts_lines"], x["ledger_lines"]) for x in out] == [(1, 0), (1, 1), (1, 2)]
    assert final == {"starts_lines": 1, "ledger_lines": 2}
    led.write_text('{"exp": "G4-1", "tid": "s33000"}\n{"exp": "G4-1", "tid": "s33001", "x": 1}\n')   # line 2 redone
    rc, out, _ = verify(s)
    assert rc == 1 and out[2]["status"].startswith("MATCHES NO") and out[1]["status"] == "OK"
    led.write_text('{"exp": "G4-1", "tid": "s33000"}\n')                                         # end cut
    rc, out, _ = verify(s)
    assert rc == 1 and out[2]["ledger_lines"] is None
    assert CB.main(["--results", str(s["res"]), "--beacon", str(s["wt"] / "scored_run" / "LEDGER_BEACON.txt"),
                    "--secret", str(s["tmp"] / "none")]) == 2


def test_a_failed_push_is_retried_at_the_next_time(setup):
    s = setup
    os.rename(s["remote"], str(s["remote"]) + ".away")
    r = beacon(s)
    assert r.returncode == 0 and "push failed" in r.stderr
    os.rename(str(s["remote"]) + ".away", s["remote"])
    assert beacon(s).returncode == 0 and len(remote_lines(s)) == 2


def test_fixed_times_and_a_stuck_push_does_not_stop_the_heartbeat(setup):
    """Pushes every second (on the second); git push hangs and is cut by PUSH_TIMEOUT_S; the heartbeat goes on."""
    s = setup
    real = subprocess.run(["bash", "-c", "command -v git"], capture_output=True, text=True).stdout.strip()
    (s["bin"] / "git").write_text(f'#!/bin/bash\nfor a in "$@"; do [ "$a" = push ] && exec sleep 30; done\n'
                                  f'exec {real} "$@"\n')
    (s["bin"] / "git").chmod(0o755)
    env = {**s["env"], "BEACON_ONCE": "0", "HB_PERIOD_S": "0.2", "PUSH_TIMEOUT_S": "2"}
    p = subprocess.Popen(["bash", str(SH), str(s["res"]), str(s["wt"]), str(s["stop"]), str(s["secret"]), "1",
                          str(s["hb"])], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    time.sleep(4.5)
    s["stop"].write_text("after the last re-run\n")
    out, err = p.communicate(timeout=30)
    assert p.returncode == 0 and "beacon ended" in out and "timed out" in err
    hb = s["hb"].read_text().splitlines()
    assert len(hb) >= 10                                                  # 0.2 s apart while pushes hung for 2 s
    notes = (s["wt"] / "scored_run" / "LEDGER_BEACON.txt").read_text().splitlines()
    assert len(notes) >= 2
    secs = [n.split()[0][17:19] for n in notes[:-1]]                       # the last note is the one after STOP
    assert len(set(secs)) == len(secs)
    assert verify(s)[0] == 0


def test_refuses_another_branch_a_secret_in_the_worktree_and_never_writes_the_results(setup):
    s = setup
    before = {p: p.read_bytes() for p in s["res"].rglob("*")}
    git("checkout", "-q", "-b", "main", cwd=s["wt"])
    r = beacon(s)
    assert r.returncode == 2 and "REFUSED" in r.stderr
    git("checkout", "-q", "g4-scored-evidence", cwd=s["wt"])
    s2 = {**s, "secret": s["wt"] / "SECRET"}
    r = beacon(s2)
    assert r.returncode == 2 and "secret" in r.stderr and not (s["wt"] / "SECRET").exists()
    beacon(s, hb=False)
    assert {p: p.read_bytes() for p in s["res"].rglob("*")} == before


def test_ends_when_the_stop_file_exists(setup):
    s = setup
    s["stop"].write_text("done\n")
    r = beacon(s, env={**s["env"], "BEACON_ONCE": "0"})
    assert r.returncode == 0 and "beacon ended" in r.stdout and len(remote_lines(s)) == 1
