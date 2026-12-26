"""Independent check of the last repairs of the package tools at e3215615 (2026-12-24). Made-up files and names only; no package of the real files.

Each test states what SHOULD hold; a strict xfail marks a case that does not hold. After the repairs of the same day the marks of all 11 cases were
removed; no assertion was changed. The clean page of K1 and the pages with the note now also hold the line that says "ready", so that the note alone,
or the replaced object, decides.
Findings: docs/release/REVIEW_PACKAGE_TOOLS_2026-12-23.md, section C. Run (repository root, WSL):
  python -B -m pytest -q -p no:cacheprovider --basetemp=<a new scratch folder> tools/test_review_package_tools_4.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_artifact_bundle as B  # noqa: E402
from test_build_artifact_bundle import _git  # noqa: E402
from test_install_artifact_bundle import NAMED, OPEN, READY, SHORT, _bare, _set_content, world  # noqa: E402, F401
from test_review_package_tools import rel_of  # noqa: E402
from test_review_package_tools_2 import git_user, quiet_host  # noqa: E402
from test_review_package_tools_3 import NOTE, page, written  # noqa: E402


# ------------------------------------------------------------------------------------------ the two stops
# K1: git replaces an object by another one if refs/replace says so. The builder then reads a reader's page that nobody else gets (repaired)
def test_a_replaced_object_does_not_hide_the_note(world):  # noqa: F811
    page(world, NOTE)
    r = world["repo"]
    assert _bare(world, *NAMED, OPEN) == 1                                      # the note stops it, as it should
    old = _git(r, "rev-parse", f"HEAD:{B.READER_PAGE}").strip()
    (world["tmp"] / "clean.md").write_bytes(READY)
    new = _git(r, "hash-object", "-w", str(world["tmp"] / "clean.md")).strip()
    _git(r, "replace", old, new)
    assert _bare(world, *NAMED, OPEN) == 1


@pytest.mark.parametrize("name, value", [("GIT_WORK_TREE", "/"), ("GIT_CEILING_DIRECTORIES", "/"), ("GIT_OBJECT_DIRECTORY", "/nowhere"), ("GIT_CONFIG_COUNT", "1"),
                                         ("GIT_CONFIG_PARAMETERS", "'user.name=X'"), ("GIT_INDEX_FILE", "/nowhere"), ("GIT_NAMESPACE", "x")])
def test_no_git_variable_changes_the_answer(world, monkeypatch, name, value):  # noqa: F811
    page(world, NOTE)
    monkeypatch.setenv(name, value)
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.worktree")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "/")
    assert _bare(world, *NAMED, OPEN) == 1 and not written(world)


def test_a_work_tree_set_in_the_repository_is_refused(world):  # noqa: F811
    _git(world["repo"], "config", "core.worktree", str(world["tmp"]))
    assert _bare(world, *NAMED, OPEN) == 1 and not written(world)


@pytest.mark.parametrize("extra", [(OPEN + "=no",), ("--licence_entry_open_accepted",), ("--Licence-entry-open-accepted",), ("@" + OPEN,)])
def test_no_other_spelling_of_the_licence_switch(world, extra):  # noqa: F811
    try:
        rc = _bare(world, *NAMED, *extra)
    except SystemExit as e:
        rc = e.code
    assert rc and not written(world)


@pytest.mark.parametrize("text", [b"> Not&nbsp;available yet\n", b"> Not <b>available</b> yet\n", b"> Not<!-- x -->\n> available   yet\n", b"> THIS PAGE DESCRIBES how\nit will work\n"])
def test_the_note_is_found_in_more_spellings(world, text):  # noqa: F811
    page(world, READY + text)
    assert _bare(world, *NAMED, OPEN) == 1


# K2: a link or an invisible sign inside the note, or the same words in another order, let the build pass (repaired)
@pytest.mark.parametrize("text", [b"> Not [available](x.md) yet\n", "> Not avail​able yet\n".encode(), b"> Not yet available\n"], ids=["link", "invisible sign", "other order"])
def test_the_note_in_other_words(world, text):  # noqa: F811
    page(world, text)
    assert _bare(world, *NAMED, OPEN) == 1


# K3: --tracked-rev may name an older commit whose page has no note; nothing says that it is not the present commit (repaired)
def test_the_release_commit_is_the_present_one(world):  # noqa: F811
    page(world, NOTE)
    assert _bare(world, *NAMED, OPEN, "--tracked-rev", "HEAD~1") != 0


# ------------------------------------------------------------------------------------------ names, fail closed
# K4: a place holder in git's own settings counts as the name of the person who builds. (\"Your Name\" is refused by luck: the word \"name\" stands in the notice) (repaired)
@pytest.mark.parametrize("name, mail", [("Firstname Lastname", "you@example.com")])
def test_a_place_holder_in_git_is_no_name(world, name, mail):  # noqa: F811
    git_user(world, name, mail)
    assert _bare(world, *NAMED, OPEN) != 0


# K5: one --refuse-name is enough; the output no longer says that the Windows login was not searched for (repaired)
def test_the_tool_says_that_it_does_not_know_the_windows_login(world, capsys):  # noqa: F811
    assert _bare(world, "--refuse-name", "Zorblatt Quenby", write=False) == 0
    out = capsys.readouterr().out
    assert "Windows login" in out


# K6: a computer name with a domain is searched for only as a whole; the first part alone is not found (repaired)
def test_the_first_part_of_a_long_computer_name(world):  # noqa: F811
    quiet_host(world, host="zebulonbox.home.example")
    _set_content(world, rel_of(world, ".xml"), b"<!-- made on zebulonbox -->")
    assert _bare(world, *NAMED, OPEN) == 2


# K7: place holders are known in their exact words only (repaired)
@pytest.mark.parametrize("name", ["Windows-Login", "your login", "[Windows login]"])
def test_place_holders_in_near_spellings(world, name):  # noqa: F811
    assert _bare(world, "--refuse-name", name, OPEN) == 1


@pytest.mark.parametrize("name", ["", "   ", "-----", "<x>", "root", "USER", "abc"])
def test_no_empty_or_useless_name_opens_the_way(world, name):  # noqa: F811
    try:
        rc = _bare(world, "--refuse-name=" + name, OPEN)
    except SystemExit as e:
        rc = e.code
    assert rc and not written(world)


def broken(*_a, **_k):
    raise OSError("made up")


@pytest.mark.parametrize("what", ["no login", "administrator", "no computer name", "localhost", "no git name", "no git mail", "short git name", "other home folder", "git is not there"])
def test_every_missing_name_stops_the_build(world, monkeypatch, what):  # noqa: F811
    r = world["repo"]
    if what == "no login":
        monkeypatch.setattr(B, "system_login", broken)
    elif what == "administrator":
        monkeypatch.setattr(B, "system_login", lambda: "root")
    elif what == "no computer name":
        monkeypatch.setattr(B.socket, "gethostname", broken)
    elif what == "localhost":
        monkeypatch.setattr(B.socket, "gethostname", lambda: "localhost")
    elif what == "short git name":
        git_user(world, "Bo")
    elif what == "git is not there":
        monkeypatch.setenv("PATH", str(world["tmp"] / "empty"))
    else:
        for v in ("HOME", "XDG_CONFIG_HOME"):
            monkeypatch.setenv(v, str(world["tmp"] / "no settings here"))
        for k in {"no git name": ["user.name"], "no git mail": ["user.email"], "other home folder": ["user.name", "user.email"]}[what]:
            _git(r, "config", "--unset", k)
    assert _bare(world, *NAMED, OPEN) != 0 and not written(world)
    assert (_bare(world, *NAMED, OPEN, SHORT) == 0) is (what in ("administrator", "localhost", "short git name"))      # only after the person has looked
