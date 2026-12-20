"""Tests of experiments/E9_scored_g4/patches/03R_selfcheck_defaults_ledger.patch (round 3: the selfcheck defaults
without a hard-coded record; PROPOSAL) and of its listing in R3_apply_freeze_patches.patch.

Static checks always run. The behaviour checks copy this tree's tools/freeze_groups.py and tools/freeze_tests.sh into
a temporary git repository and apply 03R there; they skip when 03R does not apply to this tree (it is written against
the merged freeze base: main + the merge-plan 9.6 merges, where the P-200 (4) EXTRA_REST commit and g4-launcher-fix
have changed both files; they run in the PR3 dry-run clone). No MuJoCo, nothing outside tmp_path is written.

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest -q -p no:cacheprovider \
      tools/test_freeze_patch_03r.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PATCHES = REPO / "experiments" / "E9_scored_g4" / "patches"
P03R = PATCHES / "03R_selfcheck_defaults_ledger.patch"
PR3AFP = PATCHES / "R3_apply_freeze_patches.patch"
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}


def test_03r_is_a_plain_git_diff_of_the_two_tool_files_with_no_hard_coded_record():
    data = P03R.read_bytes()
    assert data.startswith(b"diff --git ") and b"\r" not in data              # the series' format (no header)
    text = data.decode("utf-8")
    files = re.findall(r"^diff --git a/(\S+) b/\1$", text, re.M)
    assert files == ["tools/freeze_groups.py", "tools/freeze_tests.sh"]
    added = [ln for ln in text.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    assert not [ln for ln in added if re.search(r"(PR2|PR3|D10)/s\d+", ln)]      # no key written anywhere
    assert not [ln for ln in added if re.search(r"\b28\d{3}\b|\b52\d{4}\b", ln)]  # no seed or draw
    assert any("def selfcheck_key(" in ln for ln in added) and any("selfcheck-key" in ln for ln in added)


def test_r3_apply_patch_records_03r_hash_and_supersedes_03():
    text = PR3AFP.read_text(encoding="utf-8")
    h = hashlib.sha256(P03R.read_bytes()).hexdigest()
    assert f"+03R_selfcheck_defaults_ledger.patch {h}" in text
    assert "-03_E3A_selfcheck_defaults_pr2.patch 24501a1c" in text
    assert "+SUPERSEDED_REAL='03_E3A_selfcheck_defaults_pr2.patch'" in text
    assert re.search(r"^\+case \"\$KEY\" in PR\[23\]/s", text, re.M)
    assert f"| `{h}` |" in text                                                  # APPLY_ORDER.md row 03R
    assert not re.search(r"^diff --git a/experiments/E9_scored_g4/patches/0", text, re.M)   # no series file edited


def test_new_patch_names_do_not_trip_the_unlisted_patch_refusal():
    # apply_freeze_patches.sh refuses any file matching [0-9][0-9]_*.patch that is not in the series
    for p in (P03R, PR3AFP):
        assert not re.fullmatch(r"[0-9][0-9]_.*\.patch", p.name)


# ---- behaviour (only where 03R applies to this tree) ----------------------------------------------------------------
def _git(repo, *a, check=True):
    return subprocess.run(["git", "-C", str(repo), *a], check=check, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV})


@pytest.fixture
def patched(tmp_path):
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    for f in ("freeze_groups.py", "freeze_tests.sh"):
        shutil.copy(REPO / "tools" / f, repo / "tools" / f)
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    r = _git(repo, "apply", "--check", str(P03R), check=False)
    if r.returncode != 0:
        pytest.skip("03R does not apply to this tree's freeze tools (needs the merged freeze base; runs in the PR3 "
                    f"dry-run clone): {r.stderr.strip()[:200]}")
    _git(repo, "apply", str(P03R))
    spec = importlib.util.spec_from_file_location("fg_03r", repo / "tools" / "freeze_groups.py")
    fg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fg)
    res = tmp_path / "results"
    (res / "PR3").mkdir(parents=True)
    (res / "LEDGER.txt").write_text("".join(json.dumps({"exp": "PR3", "tid": f"s{s}"}) + "\n" for s in (28166, 28163, 28170)))
    return {"repo": repo, "fg": fg, "res": res, "tmp": tmp_path}


def test_key_is_derived_from_the_ledger(patched):
    fg, res = patched["fg"], patched["res"]
    assert fg.selfcheck_key(res) == "PR3/s28163"
    assert fg.selfcheck_key(res / "nothing") is None
    r = subprocess.run([sys.executable, "-B", str(patched["repo"] / "tools/freeze_groups.py"), "selfcheck-key", str(res)],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "PR3/s28163"


def test_precondition_without_results_is_missing_and_with_the_record_is_ok(patched):
    fg, res = patched["fg"], patched["res"]
    pre = {k: v for k, v in fg.preconditions(patched["repo"], env={}).items() if "selfcheck" in k}
    assert list(pre.values()) == [False] and "G4_SELFCHECK_RESULTS not set" in next(iter(pre))
    pre = {k: v for k, v in fg.preconditions(patched["repo"], env={"G4_SELFCHECK_RESULTS": str(res)}).items()
           if "selfcheck" in k}
    assert list(pre.values()) == [False] and "PR3/s28163.json" in next(iter(pre))
    (res / "PR3" / "s28163.json").write_text("{}")
    pre = {k: v for k, v in fg.preconditions(patched["repo"], env={"G4_SELFCHECK_RESULTS": str(res)}).items()
           if "selfcheck" in k}
    assert list(pre.values()) == [True]


@pytest.mark.skipif(sys.platform != "linux", reason="bash script; WSL/Linux")
def test_full_freeze_run_refuses_without_results_or_with_another_key(patched):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(patched["tmp"]), "RUBIKNETIC_PY": sys.executable}
    sh = patched["repo"] / "tools" / "freeze_tests.sh"
    r = subprocess.run(["bash", str(sh), "--log-dir", str(patched["tmp"] / "l1")], env=env, capture_output=True,
                       text=True, timeout=120, stdin=subprocess.DEVNULL)
    assert r.returncode == 2 and "G4_SELFCHECK_RESULTS is not set" in r.stderr
    r = subprocess.run(["bash", str(sh), "--log-dir", str(patched["tmp"] / "l2")], capture_output=True, text=True,
                       env={**env, "G4_SELFCHECK_RESULTS": str(patched["res"]), "G4_SELFCHECK_KEY": "PR3/s28166"},
                       timeout=120, stdin=subprocess.DEVNULL)
    assert r.returncode == 2 and "differs from the P-200 (3) key PR3/s28163" in r.stderr
    r = subprocess.run(["bash", str(sh), "--log-dir", str(patched["tmp"] / "l3")], capture_output=True, text=True,
                       env={**env, "G4_SELFCHECK_RESULTS": str(patched["tmp"] / "empty")}, timeout=120,
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 2 and "no selfcheck key derivable" in r.stderr
