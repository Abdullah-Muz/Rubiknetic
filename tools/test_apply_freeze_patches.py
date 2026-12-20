"""Tests of tools/apply_freeze_patches.sh (freeze-time patch series, P-202 (2); PROPOSAL, never run for real).

AFP_TEST=1 with AFP_REPO = a synthetic git repository under tmp_path and AFP_SERIES = a series file of that
repository's own small patches; the real series is checked separately (names, order, hashes, APPLY_ORDER.md). No
MuJoCo, nothing outside tmp_path is written.

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest -q -rA -p no:cacheprovider \
      tools/test_apply_freeze_patches.py
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SCRIPT = HERE / "apply_freeze_patches.sh"
PATCHES = REPO / "experiments" / "E9_scored_g4" / "patches"
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="bash script; WSL/Linux")

# files the real script requires before it applies anything (merge1 + merge2 done); the synthetic repo holds them
REQUIRED = {
    "tools/verify_g4.py": "x = 1\n",
    "experiments/E9_scored_g4/verdict.py": "# --run-stopped\nV = 1\n",
    "experiments/D36_pilot_report/test_pr2_report.py": "T = 1\n",
    "tools/freeze_groups.py": 'EXTRA_REST = ("experiments/D36_pilot_report/test_pr2_report.py",)\n',
}
BASE = {**REQUIRED, "a.txt": "one\ntwo\nthree\n", "b.txt": "alpha\nbeta\n",
        "tools/freeze_tests.sh": 'export G4_SELFCHECK_KEY="${G4_SELFCHECK_KEY:-D10/s28145}"\n'}


def _git(repo, *a, check=True):
    return subprocess.run(["git", "-C", str(repo), *a], check=check, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV})


def _diff(repo, rel, new):
    """A patch (git diff) turning rel's committed text into new; the work tree is restored afterwards."""
    p = repo / rel
    old = p.read_text() if p.exists() else None
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(new)
    if old is None:
        _git(repo, "add", "-N", rel)
    d = _git(repo, "diff", "--", rel).stdout
    if old is None:
        _git(repo, "rm", "-q", "--cached", rel)
        p.unlink()
    else:
        p.write_text(old)
    assert d.startswith("diff --git"), d
    return d


@pytest.fixture
def env(tmp_path):
    repo = tmp_path / "repo"
    for rel, text in BASE.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text)
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    pdir = tmp_path / "patches"
    pdir.mkdir()
    p01 = _diff(repo, "a.txt", "one\nTWO\nthree\n")
    (repo / "a.txt").write_text("one\nTWO\nthree\n")             # 02 is made on top of 01 (it needs 01 applied)
    _git(repo, "commit", "-q", "-am", "tmp")
    p02 = _diff(repo, "a.txt", "one\nTWO\nthree\nfour\n")
    _git(repo, "reset", "-q", "--hard", "HEAD~1")
    series = [("01_first.patch", p01), ("02_second_depends_on_first.patch", p02),
              ("03_E3A_selfcheck.patch", _diff(repo, "tools/freeze_tests.sh",
                                               'export G4_SELFCHECK_KEY="${G4_SELFCHECK_KEY:-PR2/s28151}"\n')),
              ("04_new_file.patch", _diff(repo, "c.txt", "new\n"))]
    lines = []
    for name, text in series:
        (pdir / name).write_text(text)
        lines.append(f"{name} {hashlib.sha256(text.encode()).hexdigest()}")
    (tmp_path / "series.txt").write_text("\n".join(lines) + "\n")
    e = {k: v for k, v in os.environ.items() if not k.startswith("AFP_")}
    e.update(AFP_TEST="1", AFP_REPO=str(repo), AFP_SERIES=str(tmp_path / "series.txt"), AFP_PATCH_DIR=str(pdir),
             **GIT_ENV)
    return {"repo": repo, "env": e, "pdir": pdir, "series": tmp_path / "series.txt", "tmp": tmp_path}


def run(env, *args):
    return subprocess.run(["bash", str(SCRIPT), *args], env=env["env"], capture_output=True, text=True, timeout=120,
                          stdin=subprocess.DEVNULL)


def tree(repo):
    return {str(p.relative_to(repo)): p.read_bytes() for p in sorted(repo.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(repo).parts}


def status(repo):
    return _git(repo, "status", "--porcelain").stdout


KEY = ("--selfcheck-key", "PR2/s28151")


# ---- refusals: nothing changes -------------------------------------------------------------------------------------
def test_check_mode_checks_the_whole_series_and_changes_nothing(env):
    before = tree(env["repo"])
    r = run(env, "--check", *KEY)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "4 patch(es) apply in order" in r.stdout and "nothing was changed" in r.stdout
    assert tree(env["repo"]) == before and status(env["repo"]) == ""


def test_apply_applies_in_order_to_index_and_work_tree_and_never_commits(env):
    head = _git(env["repo"], "rev-parse", "HEAD").stdout
    r = run(env, *KEY)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (env["repo"] / "a.txt").read_text() == "one\nTWO\nthree\nfour\n"
    assert (env["repo"] / "c.txt").read_text() == "new\n"
    assert "PR2/s28151" in (env["repo"] / "tools/freeze_tests.sh").read_text()
    assert _git(env["repo"], "rev-parse", "HEAD").stdout == head                  # no commit
    st = status(env["repo"])
    assert "M  a.txt" in st and "A  c.txt" in st and "M  tools/freeze_tests.sh" in st, st   # staged (--index)
    order = [m.group(1) for m in re.finditer(r"applied (\d\d)_", r.stdout)]
    assert order == ["01", "02", "03", "04"], r.stdout
    assert "This script does not commit" in r.stdout


def test_refuses_whole_series_if_any_patch_fails_the_check(env):
    p = env["pdir"] / "04_new_file.patch"
    (env["repo"] / "c.txt").write_text("in the way\n")           # an untracked file where 04 creates one
    before = tree(env["repo"])
    r = run(env, *KEY)
    assert r.returncode == 2 and "04_new_file.patch" in r.stderr and "nothing was changed" in r.stderr, r.stderr
    assert tree(env["repo"]) == before and (env["repo"] / "a.txt").read_text() == "one\ntwo\nthree\n"
    assert p.exists()


def test_refuses_a_patch_that_does_not_apply_after_the_earlier_ones(env):
    """02 is made on top of 01; with 01 dropped from the series, 02 fails the sequential check."""
    lines = env["series"].read_text().splitlines()
    env["series"].write_text("\n".join(lines[1:]) + "\n")
    (env["pdir"] / "01_first.patch").unlink()                     # neither listed nor present
    r = run(env, "--check", *KEY)
    assert r.returncode == 2 and "02_second_depends_on_first.patch" in r.stderr, r.stderr
    assert status(env["repo"]) == ""


def test_refuses_a_changed_patch_file(env):
    p = env["pdir"] / "01_first.patch"
    p.write_text(p.read_text().replace("+TWO", "+TWO!"))
    r = run(env, "--check", *KEY)
    assert r.returncode == 2 and "SHA-256" in r.stderr and "01_first.patch" in r.stderr, r.stderr


def test_refuses_a_missing_patch_and_an_unlisted_numbered_patch(env):
    (env["pdir"] / "05_extra.patch").write_text("x\n")
    r = run(env, "--check", *KEY)
    assert r.returncode == 2 and "05_extra.patch" in r.stderr and "not in the series" in r.stderr, r.stderr
    (env["pdir"] / "05_extra.patch").unlink()
    (env["pdir"] / "03_E3A_selfcheck.patch").unlink()
    r = run(env, "--check", *KEY)
    assert r.returncode == 2 and "03_E3A_selfcheck.patch" in r.stderr and "missing" in r.stderr, r.stderr


def test_refuses_local_changes_to_a_touched_file(env):
    (env["repo"] / "b.txt").write_text("untouched by the series\n")      # a change elsewhere is not our business
    assert run(env, "--check", *KEY).returncode == 0
    (env["repo"] / "a.txt").write_text("one\ntwo\nthree\nlocal\n")
    r = run(env, *KEY)
    assert r.returncode == 2 and "a.txt" in r.stderr and "differs from HEAD" in r.stderr, r.stderr
    _git(env["repo"], "add", "a.txt")                                     # staged counts too
    (env["repo"] / "a.txt").write_text("one\ntwo\nthree\n")
    r = run(env, *KEY)
    assert r.returncode == 2 and "a.txt" in r.stderr, r.stderr


def test_selfcheck_key_is_required_and_must_match_the_E3A_patch(env):
    r = run(env, "--check")
    assert r.returncode == 2 and "--selfcheck-key" in r.stderr
    r = run(env, "--check", "--selfcheck-key", "PR2/s28152")
    assert r.returncode == 2 and "PR2/s28151" in r.stderr and "user decision" in r.stderr, r.stderr
    r = run(env, "--check", "--selfcheck-key", "D10/s28145")
    assert r.returncode == 2 and "PR2/s" in r.stderr
    assert status(env["repo"]) == ""


def test_says_when_the_series_is_already_applied(env):
    assert run(env, *KEY).returncode == 0
    _git(env["repo"], "commit", "-q", "-m", "freeze")
    r = run(env, "--check", *KEY)
    assert r.returncode == 2 and "already applied" in r.stderr, r.stderr


def test_refuses_before_the_merges(env):
    for rel, why in (("tools/verify_g4.py", "g7-repro-guide"), ("experiments/D36_pilot_report/test_pr2_report.py",
                                                                 "g4-pr2-report")):
        _git(env["repo"], "rm", "-q", rel)
        _git(env["repo"], "commit", "-q", "-m", f"drop {rel}")
        r = run(env, "--check", *KEY)
        assert r.returncode == 2 and why in r.stderr, r.stderr
        _git(env["repo"], "revert", "--no-edit", "HEAD")
    (env["repo"] / "experiments/E9_scored_g4/verdict.py").write_text("V = 1\n")
    _git(env["repo"], "commit", "-q", "-am", "old verdict")
    r = run(env, "--check", *KEY)
    assert r.returncode == 2 and "g4-freeze-prep" in r.stderr, r.stderr


def test_test_mode_refuses_the_real_repository(env):
    env["env"]["AFP_REPO"] = "/mnt/c/dev/Rubiknetic"
    r = run(env, "--check", *KEY)
    assert r.returncode == 2 and "real repository" in r.stderr


def test_unknown_argument_and_help():
    r = subprocess.run(["bash", str(SCRIPT), "--bogus"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert r.returncode == 2
    r = subprocess.run(["bash", str(SCRIPT), "--help"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert r.returncode == 0 and "--selfcheck-key" in r.stdout


# ---- the real series -----------------------------------------------------------------------------------------------
def _real_series():
    txt = SCRIPT.read_text(encoding="utf-8")
    block = re.search(r"^SERIES_REAL='\n(.*?)^'", txt, re.S | re.M)
    assert block, "SERIES_REAL block not found"
    return [ln.split() for ln in block.group(1).splitlines() if ln.strip()]


def test_real_series_files_hashes_and_apply_order_doc_agree():
    series = _real_series()
    names = [n for n, _ in series]
    assert [n[:2] for n in names] == [f"{i:02d}" for i in range(1, len(names) + 1)]
    numbered = sorted(p.name for p in PATCHES.glob("[0-9][0-9]_*.patch"))
    assert numbered == names
    for n, h in series:
        data = (PATCHES / n).read_bytes()
        assert hashlib.sha256(data).hexdigest() == h, n
        assert b"\r" not in data and data.startswith(b"diff --git "), n
    doc = (PATCHES / "APPLY_ORDER.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d\d) \| `(\S+\.patch)` \|.*?\| `([0-9a-f]{64})` \|", doc, re.M)
    assert [(f"{n}", f, h) for n, f, h in rows] == [(n[:2], n, h) for n, h in series]


def test_real_E3A_patch_carries_the_key_the_script_compares():
    e3a = [n for n, _ in _real_series() if "E3A" in n]
    assert len(e3a) == 1
    text = (PATCHES / e3a[0]).read_text(encoding="utf-8")
    assert re.search(r'^\+export G4_SELFCHECK_KEY="\$\{G4_SELFCHECK_KEY:-PR2/s28151\}"', text, re.M)


# ---- awaiting review (P-204 (3): reason-mapping part D is applied only after review) -------------------------------
def test_awaiting_review_is_checked_and_reported_but_applying_is_refused(env):
    env["env"]["AFP_AWAITING"] = "04_new_file.patch"
    before = tree(env["repo"])
    r = run(env, "--check", *KEY)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "4 patch(es) apply in order" in r.stdout and "04_new_file.patch is AWAITING REVIEW" in r.stdout, r.stdout
    r = run(env, *KEY)
    assert r.returncode == 2 and "awaiting review: 04_new_file.patch" in r.stderr and "nothing was changed" in r.stderr
    assert tree(env["repo"]) == before and status(env["repo"]) == ""
    env["env"]["AFP_AWAITING"] = ""                                      # review recorded: the series applies
    assert run(env, *KEY).returncode == 0 and (env["repo"] / "c.txt").read_text() == "new\n"


def test_awaiting_review_name_must_be_in_the_series(env):
    env["env"]["AFP_AWAITING"] = "09_not_listed.patch"
    r = run(env, "--check", *KEY)
    assert r.returncode == 2 and "09_not_listed.patch" in r.stderr and "not in the series" in r.stderr, r.stderr


def test_real_part_d_patch_is_listed_as_awaiting_review():
    txt = SCRIPT.read_text(encoding="utf-8")
    m = re.search(r"^AWAITING_REVIEW_REAL='([^']*)'", txt, re.M)
    assert m and m.group(1).split() == ["09_reason_mapping_D.patch"], m
    assert "09_reason_mapping_D.patch" in [n for n, _ in _real_series()]
    doc = (PATCHES / "APPLY_ORDER.md").read_text(encoding="utf-8")
    row = next(ln for ln in doc.splitlines() if ln.startswith("| 09 |"))
    assert "AWAITING REVIEW" in row and "P-204 (3)" in row, row
