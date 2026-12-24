"""Check of the last repairs of the release package tools at 4a1dd3fa (2026-12-23), by the reviewer. Made-up files and names only.

Each test states what SHOULD hold. A strict xfail marks a case that does not hold today; it turns red once it does.
Findings: docs/release/REVIEW_PACKAGE_TOOLS_2026-12-23.md, last section. Run (repository root, WSL):
  python -B -m pytest -q -p no:cacheprovider --basetemp=<a new scratch folder> tools/test_review_package_tools_3.py
"""
from __future__ import annotations

import io
import json
import os
import struct
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_artifact_bundle as B  # noqa: E402
from test_build_artifact_bundle import _git, _write  # noqa: E402
from test_install_artifact_bundle import NAMED, OPEN, SHORT, _bare, _build, _install, _set_content, world  # noqa: E402, F401
from test_review_package_tools import hole, rel_of  # noqa: E402
from test_review_package_tools_2 import at_write, disk_full, git_user, quiet_host, write_order  # noqa: E402

NOTE = b"> **Not available yet (2026-12-23).** There is no release and no download today.\n"


def page(w, text: bytes) -> None:
    (w["repo"] / B.READER_PAGE).write_bytes(text)
    _git(w["repo"], "commit", "-qam", "reader's page")


def other_repo(w) -> Path:
    """A second made-up repository with the same list and manifests, but a reader's page without the note."""
    r = w["tmp"] / "elsewhere"
    r.mkdir()
    _git(r, "init", "-q")
    for rel in (B.LIST_REL, B.MANIFEST_REL, *B.CROSS_MANIFESTS, "LICENSE", "NOTICE"):
        _write(r, rel, (w["repo"] / rel).read_bytes())
    _write(r, B.READER_PAGE, b"ready\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "x")
    return r


def written(w) -> bool:
    return any((w["tmp"] / "pkg").glob("*")) if (w["tmp"] / "pkg").exists() else False


# ------------------------------------------------------------------------------------------ ways around the licence point and the page
@pytest.mark.parametrize("extra", [(), ("--list",), ("--json", "plan.json"), ("--refuse-name", "Zorblatt Quenby"), (SHORT,)])
def test_no_other_switch_replaces_the_licence_switch(world, extra):  # noqa: F811
    extra = tuple(str(world["tmp"] / x) if x.endswith(".json") else x for x in extra)
    assert _bare(world, *NAMED, *extra) == 1 and not written(world)


@pytest.mark.parametrize("extra", [(), (OPEN,), ("--version", "v0.0.1", "--out", "pkg", OPEN)])
def test_a_dry_run_never_writes_an_archive(world, extra):  # noqa: F811
    extra = tuple(str(world["tmp"] / x) if x == "pkg" else x for x in extra)
    assert _bare(world, *NAMED, *extra, write=False) == 0 and not written(world)


@pytest.mark.parametrize("name", ["LICENCE_ENTRY_OPEN_ACCEPTED", "RUBIKNETIC_LICENCE_ENTRY_OPEN_ACCEPTED"])
def test_a_variable_with_the_name_of_the_switch_does_nothing(world, monkeypatch, name):  # noqa: F811
    monkeypatch.setenv(name, "1")
    assert _bare(world, *NAMED) == 1 and not written(world)


def test_an_edited_list_file_does_not_help(world):  # noqa: F811
    p = world["repo"] / B.LIST_REL
    doc = json.loads(p.read_text())
    doc["licence_entry_open_accepted"] = True
    p.write_text(json.dumps(doc))
    assert _bare(world, *NAMED) == 1 and _bare(world, *NAMED, OPEN) == 1 and not written(world)


@hole("G1: argparse takes shortened switches, so --lic is enough to state the owner's decision")
@pytest.mark.parametrize("short", ["--lic", "--licence"])
def test_the_licence_switch_must_be_written_out(world, short):  # noqa: F811
    try:
        rc = _bare(world, *NAMED, short)
    except SystemExit as e:
        rc = e.code
    assert rc != 0 and not written(world)


@hole("G2: GIT_DIR in the environment sends every git question to another repository: page, manifests, licence, names, tag time")
def test_git_dir_does_not_move_the_checks_to_another_repository(world, monkeypatch):  # noqa: F811
    page(world, NOTE)
    r = other_repo(world)
    assert _bare(world, *NAMED, OPEN) == 1                                      # the note stops it, as it should
    monkeypatch.setenv("GIT_DIR", str(r / ".git"))
    assert _bare(world, *NAMED, OPEN) != 0


@hole("G3: --repo may be any repository. The page, the manifests and the git names are then read there")
def test_an_archive_is_written_only_from_the_repository_of_the_tool(world):  # noqa: F811
    page(world, NOTE)
    r = other_repo(world)
    assert B.main(["--repo", str(r), "--source-root", str(world["repo"]), "--manifest-rev", "HEAD", "--write", "--version", "v0.0.1",
                   "--out", str(world["tmp"] / "pkg"), *NAMED, OPEN]) != 0


@hole("G4: the note is found in exactly one spelling")
@pytest.mark.parametrize("text", [b"> not available yet\n", b"> **Not\n> available yet**\n", b"> Not **available** yet\n",
                                  b"> There is no release and no download today.\n"], ids=["small letters", "line break", "bold word", "second sentence left"])
def test_the_note_is_found_in_other_spellings(world, text):  # noqa: F811
    page(world, text)
    assert _bare(world, *NAMED, OPEN) == 1


# ------------------------------------------------------------------------------------------------------------------- names, fail closed
@hole("N1: the place holder <Windows login> of PACKAGE_MAINTAINER.md, left as it is, counts as a name")
def test_a_place_holder_of_the_manual_is_no_name(world):  # noqa: F811
    assert _bare(world, "--refuse-name", "<Windows login>", OPEN) != 0


def test_both_place_holders_together_do_not_build(world):  # noqa: F811
    """Refused by luck: the word "name" of the second place holder stands in the notice."""
    assert _bare(world, "--refuse-name", "<Windows login>", "--refuse-name", "<first and family name>", OPEN) != 0


@hole("N2: getpass believes LOGNAME, USER, LNAME and USERNAME. The real login is then neither searched for nor reported")
def test_the_login_is_not_taken_from_a_variable(world, monkeypatch):  # noqa: F811
    import pwd
    real = pwd.getpwuid(os.getuid()).pw_name
    assert len(real) >= 4
    _set_content(world, rel_of(world, ".xml"), b"<!-- saved by " + real.encode() + b" -->")
    assert _bare(world, *NAMED, OPEN) == 2                                      # found, as it should be
    monkeypatch.setenv("LOGNAME", "somebodyelse")
    assert _bare(world, *NAMED, OPEN) != 0


@hole("N3: names of old commits count as 'the git name', so a missing user.name of the person who builds is not reported")
def test_a_missing_git_identity_is_reported(world, monkeypatch, capsys):  # noqa: F811
    for v in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"):
        monkeypatch.setenv(v, os.devnull)
    for k in ("user.name", "user.email"):
        try:
            _git(world["repo"], "config", "--unset", k)
        except AssertionError:                                                  # was not set
            pass
    rc = _bare(world, *NAMED, OPEN)
    assert rc != 0 or "git name" in capsys.readouterr().err


@hole("N4: letters written as JSON or XML escapes, and other encodings, are missed. The list holds one JSON and one XML file")
@pytest.mark.parametrize("name,data", [
    ("Jörg Müller", json.dumps({"by": "Jörg Müller"}).encode()), ("Jörg Müller", b"<!-- J&#246;rg M&#252;ller -->"),
    ("Иван Петров", "by Иван Петров".encode("cp1251"))], ids=["JSON escape", "XML escape", "cp1251"])
def test_a_name_in_other_spellings_of_its_letters_is_refused(world, name, data):  # noqa: F811
    quiet_host(world)
    git_user(world, name)
    _set_content(world, rel_of(world, ".json"), data)
    assert _bare(world, *NAMED, OPEN) == 2


def test_a_name_in_a_mesh_is_found_in_every_case_and_encoding(world):  # noqa: F811
    """25 ways to write a name between the bytes of a mesh; the search itself, without 25 builds."""
    quiet_host(world)
    git_user(world, "Janette Builder")
    names = B.Names(SimpleNamespace(refuse_name=["Zorblatt Quenby"], repo=world["repo"])).patterns
    for enc in ("utf-8", "latin-1", "utf-16-le", "utf-16-be", "utf-32-le"):
        for text in ("JANETTE BUILDER", "janette_builder", "Janette.Builder", "xxJanetteBuilder99", "Builder, J."):
            assert B.leak(b"\0\x01\x02\xff" + text.encode(enc) + b"\0\xff", names), (enc, text)
    assert B.leak(b"\0\x01\x02\xffnothing of that kind\0\xff", names) is None


@pytest.mark.parametrize("name", ["", "   ", "abc", "....", "user", "ROOT"])
def test_a_useless_refuse_name_does_not_open_the_way(world, name):  # noqa: F811
    assert _bare(world, "--refuse-name", name, OPEN) != 0 and not written(world)


@hole("N5: a member that the zip index does not name, and the time in a member's own header, are not looked at")
@pytest.mark.parametrize("what", ["unnamed member", "time in the member"])
def test_hidden_parts_of_a_zip_are_refused(world, what):  # noqa: F811
    quiet_host(world, login="janebuilder")
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.writestr(zipfile.ZipInfo("note.npy"), b"by janebuilder " * 9, zipfile.ZIP_DEFLATED)
        f.writestr(zipfile.ZipInfo("rho.npy"), b"numbers", zipfile.ZIP_DEFLATED)
        if what == "unnamed member":
            f.filelist.pop(0)
    data = bytearray(z.getvalue())
    if what != "unnamed member":
        data = bytearray(_plain_zip())
        data[10:14] = struct.pack("<HH", 0xB9C4, 0x5D74)                        # the member's own header: 2026-11-20 23:14
    _set_content(world, rel_of(world, ".npz"), bytes(data))
    assert _bare(world, *NAMED, OPEN) == 2


def _plain_zip():
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f:
        f.writestr(zipfile.ZipInfo("rho.npy"), b"numbers")
    return z.getvalue()


# ------------------------------------------------------------------------------------------------------------- the installer's clean-up
def test_a_changed_file_stays_and_is_named(world, capsys):  # noqa: F811
    _, a = _build(world)
    order = write_order(world)
    p = world["clone"] / order[1]
    at_write(world, 6, lambda: (p.write_bytes(b"the owner's own"), disk_full()))
    assert _install(world, a) == 3
    assert p.read_bytes() == b"the owner's own" and order[1] in capsys.readouterr().err
    assert [r for r in order if (world["clone"] / r).exists()] == [order[1]]


@hole("I5: a file counts as 'written by this run' if it is a beginning of the right content, so an empty file of the owner is removed")
def test_an_empty_file_put_there_meanwhile_stays(world):  # noqa: F811
    _, a = _build(world)
    p = world["clone"] / write_order(world)[1]

    def swap():
        p.unlink()
        p.touch()
        disk_full()
    at_write(world, 6, swap)
    assert _install(world, a) == 3 and p.exists()


@hole("I6: the clean-up does not look for links on the way again. A folder exchanged for a link meanwhile leads it outside")
def test_the_clean_up_does_not_go_through_a_new_link(world):  # noqa: F811
    _, a = _build(world)
    rel = rel_of(world, "base_link_g2.stl")
    folder, away = (world["clone"] / rel).parent, world["tmp"] / "another copy"
    away.mkdir()
    theirs = away / Path(rel).name
    theirs.write_bytes((world["repo"] / rel).read_bytes())                      # the same package file in another place

    def swap():
        folder.rename(world["tmp"] / "moved away")
        folder.symlink_to(away, target_is_directory=True)
        disk_full()
    at_write(world, write_order(world).index(rel) + 3, swap)
    assert _install(world, a) == 3 and theirs.exists()


@hole("I7: a second Ctrl-C during the clean-up ends it. Files stay and are not named")
def test_a_second_interruption_still_names_what_is_left(world, capsys):  # noqa: F811
    _, a = _build(world)
    real, n = Path.unlink, []

    def stop():
        raise KeyboardInterrupt

    def unlink(self, *x, **k):
        n.append(self)
        if len(n) == 2:
            world["mp"].setattr(Path, "unlink", real)
            stop()
        return real(self, *x, **k)
    at_write(world, 8, lambda: (world["mp"].setattr(Path, "unlink", unlink), stop()))
    try:
        _install(world, a)
    except KeyboardInterrupt:
        pass
    left = [r for r in write_order(world) if (world["clone"] / r).exists()]
    err = capsys.readouterr().err
    assert all(r in err for r in left)


def test_the_real_page_still_stops_a_build_today():
    """The committed page holds the note in the spelling that the tool knows."""
    assert B.NOT_YET in (Path(__file__).resolve().parents[1] / B.READER_PAGE).read_text(encoding="utf-8")
