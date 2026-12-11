"""Fast tests for the read-only verdict re-check tools (tools/verify_g1.py, tools/verify_g2.py).

No verdict is computed here except in the opt-in test at the end (RUBIKNETIC_VERIFY_G2=1, about 15 s): argument
parsing, the missing-input exit code, the write guard (in a subprocess, because audit hooks cannot be removed), the
before/after listing, and the read-only git check on a throw-away repository.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "tools"


def _load(name: str):
    if name in sys.modules:
        return sys.modules[name]
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def g1():
    return _load("verify_g1")


@pytest.fixture(scope="module")
def g2():
    _load("verify_g1")
    return _load("verify_g2")


# ---- argument parsing ----------------------------------------------------------------------------------------------
def test_g1_args(g1):
    a = g1.parse_args([])
    assert a.repo == g1.DEFAULT_REPO == REPO and not a.skip_git_check and not a.full
    a = g1.parse_args(["--repo", "/x", "--skip-git-check", "--full", "--max-diff", "5"])
    assert a.repo == Path("/x") and a.skip_git_check and a.full and a.max_diff == 5


def test_g2_args(g2):
    a = g2.parse_args([])
    assert a.repo == REPO and not a.skip_git_check and not a.no_artifacts
    a = g2.parse_args(["--no-artifacts", "--skip-git-check"])
    assert a.no_artifacts and a.skip_git_check
    with pytest.raises(SystemExit):
        g2.parse_args(["--bogus"])


def test_exit_codes(g1):
    assert (g1.EXIT_SAME, g1.EXIT_DIFF, g1.EXIT_MISSING) == (0, 1, 2)


# ---- missing inputs: exit 2, nothing written -----------------------------------------------------------------------
@pytest.mark.parametrize("tool", ["verify_g1", "verify_g2"])
def test_missing_inputs_exit_2_and_no_write(tool, tmp_path, capsys):
    _load("verify_g1")
    mod = _load(tool)
    (tmp_path / "experiments").mkdir()
    before = mod.snapshot(tmp_path)
    assert mod.main(["--repo", str(tmp_path)]) == 2
    assert "INPUTS MISSING" in capsys.readouterr().out
    assert mod.snapshot(tmp_path) == before


def test_missing_committed_output_is_reported(g1, tmp_path):
    e7 = tmp_path / g1.G1_DIR
    for n in g1.G1_INPUTS:
        p = e7 / n
        if n in ("results", "results_nomag"):
            p.mkdir(parents=True, exist_ok=True)
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x")
    assert g1.missing_inputs(e7, g1.G1_INPUTS) == []
    (e7 / "RESULTS.md").unlink()
    assert g1.missing_inputs(e7, g1.G1_INPUTS) == [str(e7 / "RESULTS.md")]


# ---- write guard (subprocess: an audit hook stays for the life of the process) --------------------------------------
def test_write_guard_blocks_writes_under_root_only(tmp_path):
    guarded, free = tmp_path / "guarded", tmp_path / "free"
    guarded.mkdir()
    free.mkdir()
    (guarded / "existing.txt").write_text("keep")
    code = textwrap.dedent(f"""
        import os, shutil, sys
        from pathlib import Path
        sys.path.insert(0, {str(TOOLS)!r})
        import verify_g1 as V
        g, f = Path({str(guarded)!r}), Path({str(free)!r})
        V.install_write_guard(g)
        assert (g / "existing.txt").read_text() == "keep"                   # reads are allowed
        os.close(os.open(g / "existing.txt", os.O_RDONLY))
        blocked = [
            lambda: open(g / "new.txt", "w"),
            lambda: open(g / "existing.txt", "a"),
            lambda: open(g / "existing.txt", "r+"),
            lambda: (g / "existing.txt").write_text("changed"),
            lambda: (g / "touched").touch(),
            lambda: os.open(g / "fd.txt", os.O_WRONLY | os.O_CREAT),
            lambda: os.mkdir(g / "d"),
            lambda: os.rename(g / "existing.txt", g / "moved.txt"),
            lambda: os.replace(g / "existing.txt", g / "moved.txt"),
            lambda: os.remove(g / "existing.txt"),
            lambda: os.utime(g / "existing.txt"),
            lambda: shutil.copyfile(g / "existing.txt", g / "copy.txt"),
            lambda: shutil.copyfile(g / "existing.txt", g / ".." / "guarded" / "copy2.txt"),
        ]
        for i, fn in enumerate(blocked):
            try:
                fn()
            except V.WriteBlocked:
                continue
            raise SystemExit(f"write {{i}} was not blocked")
        (f / "ok.txt").write_text("fine")                                   # outside the root: allowed
        V.clear_write_guard()
        (g / "after_clear.txt").write_text("fine")                          # inert once cleared
        print("GUARD_OK")
    """)
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "GUARD_OK" in r.stdout
    assert sorted(p.name for p in guarded.iterdir()) == ["after_clear.txt", "existing.txt"]
    assert (guarded / "existing.txt").read_text() == "keep"
    assert (free / "ok.txt").read_text() == "fine"


# ---- before/after listing ------------------------------------------------------------------------------------------
def test_snapshot_detects_new_changed_removed(g1, tmp_path):
    (tmp_path / "a").write_text("1")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b").write_text("2")
    s0 = g1.snapshot(tmp_path)
    assert set(s0) == {"a", "sub", os.path.join("sub", "b")}
    assert g1.snapshot_changes(s0, g1.snapshot(tmp_path)) == []
    (tmp_path / "a").write_text("longer")
    (tmp_path / "sub" / "b").unlink()
    (tmp_path / "c").write_text("3")
    ch = g1.snapshot_changes(s0, g1.snapshot(tmp_path))
    assert "new: c" in ch and f"removed: {os.path.join('sub', 'b')}" in ch and "changed: a" in ch


# ---- read-only git check on a throw-away repository ----------------------------------------------------------------
def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c",
                           "commit.gpgsign=false", "-C", str(cwd), *args],
                          capture_output=True, text=True, check=True).stdout.strip()


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_frozen_path_check_reports_and_does_not_touch_index(g1, g2, tmp_path):
    _git(tmp_path, "init", "-q")
    (tmp_path / "frozen").mkdir()
    (tmp_path / "frozen" / "f.py").write_text("a = 1\n")
    (tmp_path / "other.py").write_text("x\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _git(tmp_path, "rev-parse", "HEAD")
    man = {"commit": base, "frozen_paths": ["frozen"]}

    res = g1.frozen_path_check(tmp_path, man)
    assert res["error"] is None and res["committed"] == [] and res["uncommitted"] == []
    assert g2.code_problems_readonly(res) == []

    (tmp_path / "other.py").write_text("y\n")                             # outside the frozen paths: ignored
    _git(tmp_path, "commit", "-q", "-am", "other")
    assert g1.frozen_path_check(tmp_path, man)["committed"] == []

    (tmp_path / "frozen" / "f.py").write_text("a = 2\n")
    _git(tmp_path, "commit", "-q", "-am", "frozen change")
    (tmp_path / "frozen" / "new.py").write_text("")                       # untracked file under a frozen path
    index = tmp_path / ".git" / "index"
    os.utime(tmp_path / "frozen" / "f.py", ns=(1, 1))                     # stat-dirty: plain `git status` would
    st0 = index.stat()                                                    # rewrite the index here
    res = g1.frozen_path_check(tmp_path, {**man, "commit": base + "+smoke"})
    st1 = index.stat()
    assert (st0.st_mtime_ns, st0.st_size) == (st1.st_mtime_ns, st1.st_size)
    assert res["committed"] == ["frozen/f.py"]
    assert any("frozen/new.py" in x for x in res["uncommitted"])
    probs = g2.code_problems_readonly(res)
    assert len(probs) == 2 and probs[0].startswith("frozen paths differ between the manifest commit and HEAD")

    bad = g1.frozen_path_check(tmp_path, {**man, "commit": "0" * 40})
    assert bad["error"] and g2.code_problems_readonly(bad)[0].startswith("cannot verify the frozen code")
    assert g1.frozen_path_check(tmp_path, {"commit": base})["error"]


# ---- opt-in: the real G2 re-check on this checkout (about 15 s, 125 MB) ----------------------------------------------
@pytest.mark.skipif(os.environ.get("RUBIKNETIC_VERIFY_G2") != "1", reason="opt-in: set RUBIKNETIC_VERIFY_G2=1")
def test_real_g2_recheck_writes_nothing(g1):
    e8 = REPO / "experiments" / "E8_scored_g2"
    if not (e8 / "results" / "MANIFEST.json").exists():
        pytest.skip("G2 records not present")
    have_artifacts = (REPO / "third_party_cad" / "robot" / "generated" / "xarm7_g2_1305+.xml").exists()
    before = g1.snapshot(e8)
    cmd = [sys.executable, "-B", str(TOOLS / "verify_g2.py")] + ([] if have_artifacts else ["--no-artifacts"])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, cwd=REPO)
    assert g1.snapshot(e8) == before
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    assert "equal to committed experiments/E8_scored_g2/verdict.json: True" in r.stdout
    assert json.loads((e8 / "verdict.json").read_text())["status"] == "PASS"
