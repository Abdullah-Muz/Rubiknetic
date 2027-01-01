"""Tests of experiments/E9_scored_g4/patches/03R_selfcheck_defaults_ledger.patch (round 3: the selfcheck defaults
without a hard-coded record; PROPOSAL) and of its listing in R3_apply_freeze_patches.patch.

Static checks always run. The behaviour checks copy this tree's tools/freeze_groups.py and tools/freeze_tests.sh into
a temporary git repository and classify the tree (`state_03r`):

  apply    03R applies to the copies: it is applied there and the behaviour checks run on the result;
  applied  03R applies in reverse (the series is already applied, e.g. the final freeze tree): the checks run on the
           copies as they are;
  fail     03R applies neither way and a series index of this tree lists it as a patch to apply: a table row of
           experiments/E9_scored_g4/patches/APPLY_ORDER*.md whose file cell is `03R_selfcheck_defaults_ledger.patch`
           (APPLY_ORDER_R3.md and APPLY_ORDER_VARIANT_B.md on main and the kit; APPLY_ORDER.md after
           R3_apply_freeze_patches.patch), or a `03R_selfcheck_defaults_ledger.patch <sha256>` line inside
           SERIES_REAL of tools/apply_freeze_patches.sh (merged base after R3). The tools drifted under the patch:
           test_03r_applies_or_is_applied_where_a_series_index_lists_it FAILS and the behaviour checks ERROR;
  skip     03R applies neither way and no index lists it (a tree the series does not concern).

Review R1 (REVIEW_01R_INDEPENDENT.md, finding H1): the earlier skip-on-any-non-applying 03R hid that main 1c72db6
broke 03R's context. No MuJoCo, nothing outside tmp_path is written.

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


# ---- where 03R is expected to apply (review R1) ---------------------------------------------------------------------
TOOLS = ("freeze_groups.py", "freeze_tests.sh")
PATCHES_REL = Path("experiments") / "E9_scored_g4" / "patches"


def _git(repo, *a, check=True):
    return subprocess.run(["git", "-C", str(repo), *a], check=check, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV})


def indices_listing_03r(root: Path) -> list[str]:
    """The series indices of the tree at `root` that list 03R as a patch to apply (module docstring, state fail)."""
    name = P03R.name
    hits = []
    for p in sorted((root / PATCHES_REL).glob("APPLY_ORDER*.md")):
        text = p.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^\|[^|\n]*\|\s*`" + re.escape(name) + r"`\s*\|", text, re.M):
            hits.append(p.relative_to(root).as_posix())
    sh = root / "tools" / "apply_freeze_patches.sh"
    if sh.is_file():
        m = re.search(r"^SERIES_REAL='([^']*)'", sh.read_text(encoding="utf-8", errors="replace"), re.M)
        if m and re.search(r"^" + re.escape(name) + r" [0-9a-f]{64}$", m.group(1), re.M):
            hits.append("tools/apply_freeze_patches.sh (SERIES_REAL)")
    return hits


def tool_repo(root: Path, dest: Path) -> Path:
    """A temporary git repository holding copies of root's two freeze tools, committed."""
    (dest / "tools").mkdir(parents=True)
    for f in TOOLS:
        shutil.copy(root / "tools" / f, dest / "tools" / f)
    _git(dest.parent, "init", "-q", str(dest))
    _git(dest, "add", "-A")
    _git(dest, "commit", "-q", "-m", "base")
    return dest


def carries_03r(work: Path, patch: Path) -> bool:
    """Every line that 03R adds is there and no line that only it removes: patches after it (B5) may have changed its surroundings."""
    text, there = None, True
    added, removed = set(), []
    for ln in patch.read_text(encoding="utf-8").splitlines():
        if ln.startswith("+++ b/"):
            text = (work / ln[6:]).read_text(encoding="utf-8").splitlines()
        elif text is not None and ln.startswith("+"):
            added.add(ln[1:])
            there &= ln[1:] in text
        elif text is not None and ln.startswith("-") and not ln.startswith("---"):
            removed.append((ln[1:], text))
    return bool(added) and there and not any(x in t for x, t in removed if x not in added)


def state_03r(root: Path, work: Path) -> tuple[str, str]:
    """('apply' | 'applied' | 'fail' | 'skip', reason) for root's 03R against the tool copies in `work`."""
    patch = root / PATCHES_REL / P03R.name
    fwd = _git(work, "apply", "--check", str(patch), check=False)
    if fwd.returncode == 0:
        return "apply", "03R applies to this tree's freeze tools"
    rev = _git(work, "apply", "--check", "--reverse", str(patch), check=False)
    if rev.returncode == 0:
        return "applied", "03R is already applied in this tree's freeze tools (applies in reverse)"
    if carries_03r(work, patch):
        return "applied", "03R is in this tree's freeze tools, and they were changed further after it (B5: the fifth process)"
    listed = indices_listing_03r(root)
    if listed:
        return "fail", ("03R applies neither forward nor in reverse to this tree's freeze tools, but "
                        + ", ".join(listed) + " list it as a series patch to apply: the tools drifted under the "
                        "patch (review R1 / H1); fix the tools or regenerate 03R under its own review. git: "
                        + fwd.stderr.strip()[:300])
    return "skip", ("03R does not apply to this tree's freeze tools and no series index lists it: the series does not "
                    "concern this tree")


def test_03r_applies_or_is_applied_where_a_series_index_lists_it(tmp_path):
    state, why = state_03r(REPO, tool_repo(REPO, tmp_path / "repo"))
    if state == "skip":
        pytest.skip(why)
    assert state in ("apply", "applied"), why


# ---- the classification itself, on synthetic trees ------------------------------------------------------------------
def tool_repo_from_text(dest: Path, text: str) -> Path:
    (dest / "tools").mkdir(parents=True)
    (dest / "tools" / "freeze_groups.py").write_text(text)
    (dest / "tools" / "freeze_tests.sh").write_text("#!/bin/bash\n")
    _git(dest.parent, "init", "-q", str(dest))
    _git(dest, "add", "-A")
    _git(dest, "commit", "-q", "-m", "base")
    return dest


def _synthetic(tmp_path, *, drift=False, applied=False, apply_order_row=False, series_real=False, prose_only=False):
    """A tree with stand-in freeze tools, a stand-in 03R (same file name) and the chosen indices."""
    gen = tool_repo_from_text(tmp_path / "gen", "a = 1\nb = 2\nc = 3\n")
    (gen / "tools" / "freeze_groups.py").write_text("a = 1\nb = 20\nc = 3\n")
    diff = _git(gen, "diff").stdout
    root = tmp_path / "root"
    (root / PATCHES_REL).mkdir(parents=True)
    (root / "tools").mkdir()
    body = "a = 1\nb = 20\nc = 3\n" if applied else ("a = 1\nb = 7\nc = 3\n" if drift else "a = 1\nb = 2\nc = 3\n")
    (root / "tools" / "freeze_groups.py").write_text(body)
    (root / "tools" / "freeze_tests.sh").write_text("#!/bin/bash\n")
    (root / PATCHES_REL / P03R.name).write_text(diff)
    if apply_order_row:
        (root / PATCHES_REL / "APPLY_ORDER_R3.md").write_text(
            "| # | File | SHA-256 |\n|---|---|---|\n| 03R | `" + P03R.name + "` | `" + "0" * 64 + "` |\n")
    if prose_only:
        (root / PATCHES_REL / "APPLY_ORDER.md").write_text(
            "| 03 (E3A) | **replaced by `" + P03R.name + "`** | x |\nThe file `" + P03R.name + "` is a proposal.\n")
    if series_real:
        (root / "tools" / "apply_freeze_patches.sh").write_text(
            "#!/bin/bash\nSERIES_REAL='\n02_x.patch " + "1" * 64 + "\n" + P03R.name + " " + "2" * 64 + "\n'\n")
    return root, tool_repo(root, tmp_path / "work")


def test_state_apply_when_the_tools_match_the_patch(tmp_path):
    assert state_03r(*_synthetic(tmp_path, apply_order_row=True))[0] == "apply"


def test_state_applied_when_the_patch_reverses(tmp_path):
    assert state_03r(*_synthetic(tmp_path, applied=True, series_real=True))[0] == "applied"


def test_state_applied_when_the_surroundings_changed_after_it(tmp_path):
    root, work = _synthetic(tmp_path, applied=True, series_real=True)
    (work / "tools" / "freeze_groups.py").write_text("a = 11\nb = 20\nc = 3\n")
    assert state_03r(root, work)[0] == "applied"
    (work / "tools" / "freeze_groups.py").write_text("a = 11\nb = 2\nb = 20\nc = 3\n")                  # the old line is still there too
    assert state_03r(root, work)[0] == "fail"


def test_state_fail_when_an_apply_order_table_lists_03r_and_the_tools_drifted(tmp_path):
    state, why = state_03r(*_synthetic(tmp_path, drift=True, apply_order_row=True))
    assert state == "fail" and "APPLY_ORDER_R3.md" in why and "tools/freeze_groups.py" in why


def test_state_fail_when_series_real_lists_03r_and_the_tools_drifted(tmp_path):
    state, why = state_03r(*_synthetic(tmp_path, drift=True, series_real=True))
    assert state == "fail" and "SERIES_REAL" in why


def test_state_skip_when_no_index_lists_03r(tmp_path):
    assert state_03r(*_synthetic(tmp_path, drift=True))[0] == "skip"
    # a prose mention or another row's cell naming the file is not a listing
    root, work = _synthetic(tmp_path / "p", drift=True, prose_only=True)
    assert indices_listing_03r(root) == [] and state_03r(root, work)[0] == "skip"


# ---- behaviour (on 03R applied to, or already in, this tree's freeze tools) ----------------------------------------
@pytest.fixture
def patched(tmp_path):
    repo = tool_repo(REPO, tmp_path / "repo")
    state, why = state_03r(REPO, repo)
    if state == "skip":
        pytest.skip(why)
    if state == "fail":
        pytest.fail(why)
    if state == "apply":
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
