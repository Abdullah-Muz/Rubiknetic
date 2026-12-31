"""Tests of tools/make_release_archive.py on a tiny synthetic git repository (no MuJoCo, no network, nothing written
outside pytest's tmp_path). Run (WSL or any shell with git, repository root):
  python -B -m pytest -q -p no:cacheprovider tools/test_make_release_archive.py
Like tools/test_run_logged.py, this file is outside pytest's testpaths (tests/), so it runs by hand only.
"""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_release_archive as M  # noqa: E402

SMALL = 1000


def _git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                        "-C", str(repo), *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _write(repo: Path, rel: str, data: bytes) -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


TRACKED = {
    "README.md": b"# demo\n",
    "src/pkg/__init__.py": b"x = 1\n",
    "tools/run.sh": b"#!/bin/sh\necho hi\n",
    "docs/big.pdf": b"%" * 5000,                                         # outside experiments/: kept whatever its size
    "experiments/E7_scored_m7/results/s1.json": b"{" + b" " * 4000 + b"}",   # gate folder: kept although large
    "experiments/E8_scored_g2/verdict.json": b"{}",
    "experiments/D99_dev/run.py": b"print('dev')\n" + b"#" * 3000,      # code: kept although large
    "experiments/D99_dev/config.json": b"{\"a\": 1}",                   # small data: kept
    "experiments/D99_dev/trace.npz": b"\x00" * 5000,                     # large dev data: dropped
    "experiments/D99_dev/results/big.json": b"[" + b"0," * 3000 + b"0]",  # large dev data: dropped
    ".gitignore": b"third_party_cad/\nruns/\n*.snapshot.*.zip\n",
}
UNTRACKED = {                                                           # present in the working folder, never tracked
    "third_party_cad/robot/model.step": b"private",
    "third_party_cad/cube.snapshot.1.zip": b"private",
    "runs/x/out.json": b"{}",
    "experiments/D99_dev/notes_untracked.md": b"not committed",
}


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "repo"
    for rel, data in TRACKED.items():
        _write(r, rel, data)
    _git(r, "init", "-q")
    _git(r, "add", "-A")
    _git(r, "update-index", "--chmod=+x", "tools/run.sh")
    _git(r, "commit", "-q", "-m", "base")
    for rel, data in UNTRACKED.items():
        _write(r, rel, data)
    return r


def _keep_paths(repo: Path, commit="HEAD", small=SMALL) -> list[str]:
    sha = _git(repo, "rev-parse", commit)
    return [e["path"] for e in M.select(M.tree_entries(repo, sha), small)["keep"]]


def test_selection_rules(repo):
    keep = _keep_paths(repo)
    assert keep == sorted(set(TRACKED) - {"experiments/D99_dev/trace.npz", "experiments/D99_dev/results/big.json"})
    sel = M.select(M.tree_entries(repo, _git(repo, "rev-parse", "HEAD")), SMALL)
    rules = {e["path"]: e["rule"] for e in sel["keep"] + sel["drop"]}
    assert rules["experiments/E7_scored_m7/results/s1.json"] == "keep:G1/G2 scored folder"
    assert rules["experiments/D99_dev/run.py"] == "keep:experiment code or text"
    assert rules["experiments/D99_dev/config.json"] == "keep:small experiment file"
    assert rules["docs/big.pdf"] == "keep:outside experiments/"
    assert rules["experiments/D99_dev/trace.npz"].startswith("drop:")
    assert not any(p.startswith(("third_party_cad/", "runs/")) or "untracked" in p for p in rules)  # never tracked


def test_selection_is_per_commit(repo):
    _write(repo, "experiments/D99_dev/later.json", b"{}")
    _git(repo, "add", "experiments/D99_dev/later.json")
    _git(repo, "commit", "-q", "-m", "later")
    assert "experiments/D99_dev/later.json" in _keep_paths(repo, "HEAD")
    assert "experiments/D99_dev/later.json" not in _keep_paths(repo, "HEAD~1")


@pytest.mark.parametrize("bad", ["third_party_cad/robot/x.stl", "cad/gripper.STEP", "m/cube.glb", ".claude/s.json",
                                 "deploy.pem", "a/.env", "x/cube.snapshot.2.zip", "meshes/g2.dae"])
def test_tracked_private_path_is_refused(repo, bad, capsys):
    _write(repo, bad, b"x")
    _git(repo, "add", "-f", bad)
    _git(repo, "commit", "-q", "-m", "oops")
    with pytest.raises(M.Denied):
        M.select(M.tree_entries(repo, _git(repo, "rev-parse", "HEAD")), SMALL)
    assert M.main(["--repo", str(repo)]) == 2
    assert "private or secret" in capsys.readouterr().err


def test_dry_run_is_the_default_and_writes_nothing(repo, tmp_path, capsys):
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    assert M.main(["--repo", str(repo), "--small-bytes", str(SMALL), "--list"]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "keep: 9 files" in out and "drop: 2 files" in out
    assert "KEEP" in out and "experiments/D99_dev/config.json" in out
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == before
    assert M.main(["--repo", str(repo), "--out", str(tmp_path / "a.tar.gz")]) == 1   # --out without --write


def test_write_builds_a_deterministic_archive(repo, tmp_path):
    outs = [tmp_path / "o1" / "slim.tar.gz", tmp_path / "o2" / "slim.tar.gz"]
    for o in outs:
        o.parent.mkdir()
        assert M.main(["--repo", str(repo), "--small-bytes", str(SMALL), "--write", "--out", str(o),
                       "--prefix", "demo"]) == 0
    assert hashlib.sha256(outs[0].read_bytes()).digest() == hashlib.sha256(outs[1].read_bytes()).digest()
    with tarfile.open(outs[0], "r:gz") as tar:
        names = tar.getnames()
        keep = _keep_paths(repo)
        assert names == [f"demo/{p}" for p in keep] + ["demo/ARCHIVE_MANIFEST.json"]
        for p in keep:                                                 # bytes equal the committed blobs
            assert tar.extractfile(f"demo/{p}").read() == TRACKED[p]
        assert tar.getmember("demo/tools/run.sh").mode == 0o755 and tar.getmember("demo/README.md").mode == 0o644
        ct = int(_git(repo, "show", "-s", "--format=%ct", "HEAD"))
        assert {m.mtime for m in tar.getmembers()} == {ct} and {m.uid for m in tar.getmembers()} == {0}
        man = json.loads(tar.extractfile("demo/ARCHIVE_MANIFEST.json").read())
    assert man["commit"] == _git(repo, "rev-parse", "HEAD") and [f["path"] for f in man["files"]] == keep
    assert man["summary"]["drop"]["files"] == 2 and man["rules"]["small_bytes"] == SMALL


def test_write_refuses_existing_inside_repo_and_bad_names(repo, tmp_path):
    o = tmp_path / "x.tar.gz"
    o.write_bytes(b"old")
    assert M.main(["--repo", str(repo), "--write", "--out", str(o)]) == 1 and o.read_bytes() == b"old"
    assert M.main(["--repo", str(repo), "--write", "--out", str(repo / "slim.tar.gz")]) == 1
    assert not (repo / "slim.tar.gz").exists()
    assert M.main(["--repo", str(repo), "--write", "--out", str(tmp_path / "x.zip")]) == 1
    assert M.main(["--repo", str(repo), "--write"]) == 1
    assert M.main(["--repo", str(repo), "--write", "--out", str(tmp_path / "y.tar.gz"), "--prefix", "../up"]) == 1
    assert M.main(["--repo", str(repo), "--commit", "no-such-ref"]) == 2


def test_no_network_code():
    src = (Path(M.__file__)).read_text(encoding="utf-8")
    mods = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    assert not mods & {"socket", "urllib", "http", "requests", "ftplib", "smtplib", "ssl", "asyncio"}, mods
