"""Closing review of the repaired release package tools at 431812ee (2026-12-23), by the reviewer. Made-up files only.

Each test states what SHOULD hold. A strict xfail marks a case that does not hold today; it turns red once it does.
Findings: docs/release/REVIEW_PACKAGE_TOOLS_2026-12-23.md, addendum. Run (repository root, WSL):
  python -B -m pytest -q -p no:cacheprovider tools/test_review_package_tools_2.py
"""
from __future__ import annotations

import gzip
import io
import json
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_artifact_bundle as B  # noqa: E402
import install_artifact_bundle as I  # noqa: E402
from test_build_artifact_bundle import _git, _tree  # noqa: E402
from test_install_artifact_bundle import NAME, _build, _install, _set_content, world  # noqa: E402, F401
from test_review_package_tools import hole, rel_of  # noqa: E402


def write_order(w):
    return sorted(f["path"] for f in w["files"] + w["licences"])


def at_write(w, n, do):
    """``do()`` runs when the installer opens its n-th file for writing (once)."""
    real, seen = Path.open, []

    def opened(self, mode="r", *x, **k):
        if mode == "xb":
            seen.append(self)
            if len(seen) == n:
                w["mp"].setattr(Path, "open", real)
                do()
        return real(self, mode, *x, **k)
    w["mp"].setattr(Path, "open", opened)


def disk_full():
    raise OSError(28, "No space left on device")


def bring(w, rel, data=None):
    p = w["clone"] / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((w["repo"] / rel).read_bytes() if data is None else data)
    return p


# ------------------------------------------------------------------------------------- installer: what the clean-up may remove
@pytest.mark.parametrize("error", [disk_full, lambda: (_ for _ in ()).throw(KeyboardInterrupt())], ids=["full disk", "Ctrl-C"])
def test_the_clean_up_keeps_files_and_folders_that_were_there(world, error):  # noqa: F811
    """A second run over a half filled clone fails. Good files, foreign files and an empty folder of the owner stay as they were."""
    _, a = _build(world)
    order = write_order(world)
    mine = [bring(world, order[i]) for i in (0, 3, 20)] + [bring(world, "third_party_cad/robot/my notes.txt", b"mine")]
    (world["clone"] / "third_party_cad/robot/empty of mine").mkdir()
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in mine}
    tree = _tree(world["clone"])
    at_write(world, 9, error)
    try:
        assert _install(world, a) == 3
    except KeyboardInterrupt:
        pass
    assert _tree(world["clone"]) == tree and {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in mine} == before
    assert _install(world, a) == 0


def test_a_half_written_file_of_a_crashed_run_is_named_and_not_touched(world, capsys):  # noqa: F811
    """A power cut leaves no time to clean up. The next run must not guess: it stops and names the file."""
    _, a = _build(world)
    rel = rel_of(world, "link2.stl")
    p = bring(world, rel, (world["repo"] / rel).read_bytes()[:-3])
    before = _tree(world["clone"])
    assert _install(world, a) == 2 and _tree(world["clone"]) == before
    assert rel in capsys.readouterr().out and p.stat().st_size


@hole("J1: the clean-up of one run removes files that a second run has already counted as there")
def test_two_installs_at_once_do_not_leave_gaps_after_a_success(world, capsys):  # noqa: F811
    """While the first run writes file 5, a second run starts, finds 1-4 there, installs the rest and reports 35 of 35. Then the first run finds file 5
    there, stops, and removes 1-4."""
    _, a = _build(world)
    codes = []
    at_write(world, 5, lambda: codes.append(_install(world, a)))
    codes.append(_install(world, a))
    assert codes[0] == 0 and "35 of 35 files" in capsys.readouterr().out
    assert _install(world, "--check") == 0


@hole("J2: the clean-up removes by name. A file that somebody put there after the run had written its own is removed too")
def test_the_clean_up_removes_only_what_the_run_wrote(world):  # noqa: F811
    _, a = _build(world)
    p = world["clone"] / write_order(world)[0]

    def swap_and_fail():
        p.unlink()
        p.write_bytes(b"put here by the owner meanwhile")
        disk_full()
    at_write(world, 5, swap_and_fail)
    assert _install(world, a) == 3
    assert p.exists()


def test_a_clone_reached_through_a_link_works(world):  # noqa: F811
    _, a = _build(world)
    link = world["tmp"] / "short"
    try:
        link.symlink_to(world["clone"], target_is_directory=True)
    except OSError:
        pytest.skip("no links here")
    assert I.main(["--repo", str(link), str(a)]) == 0 and _install(world, "--check") == 0


# ------------------------------------------------------------------------------------------------------- builder: private names
def quiet_host(w, login="worker", host="buildhost"):
    w["mp"].setattr(B.getpass, "getuser", lambda: login)
    w["mp"].setattr(B.socket, "gethostname", lambda: host)


def git_user(w, name, mail="someone@example.org"):
    _git(w["repo"], "config", "user.name", name)
    _git(w["repo"], "config", "user.email", mail)


def test_a_found_name_is_never_shown(world, capsys):  # noqa: F811
    quiet_host(world)
    _set_content(world, rel_of(world, "link1.stl"), b"\0\0by Zaphod.Q\0\0")
    rc, _ = _build(world, "pkg", "--refuse-name", "zaphod q")
    got = capsys.readouterr()
    assert rc == 2 and "zaphod" not in (got.out + got.err).lower() and "CONTAINS a name given with --refuse-name" in got.out


def test_a_private_name_in_a_path_of_the_package_is_refused(world, capsys):  # noqa: F811
    quiet_host(world)
    rc, a = _build(world, "pkg", "--refuse-name", "menagerie")
    assert rc != 0 and not a.exists()


@hole("Q1: if login, computer name and git names cannot be read, the tool searches for nothing and builds")
def test_an_archive_is_not_written_when_no_name_is_known(world):  # noqa: F811
    def unknown():
        raise OSError("not known")
    world["mp"].setattr(B.getpass, "getuser", unknown)
    world["mp"].setattr(B.socket, "gethostname", unknown)
    assert _build(world)[0] != 0


@hole("Q1: --write without any --refuse-name does not say that the Windows login was not searched for")
def test_a_build_without_refuse_name_says_so(world, capsys):  # noqa: F811
    quiet_host(world)
    rc, _ = _build(world)
    got = capsys.readouterr()
    assert rc != 0 or "--refuse-name" in got.out + got.err


@hole("Q2: a login of fewer than four letters is left out without a word")
def test_a_short_login_is_searched_or_reported(world, capsys):  # noqa: F811
    quiet_host(world, login="bob")
    _set_content(world, rel_of(world, ".xml"), b"<!-- by bob -->")
    rc, _ = _build(world)
    got = capsys.readouterr()
    assert rc != 0 or "too short" in got.out + got.err                # (the test folder has "short" in its name)


@hole("Q3: first name or family name alone is not found, only both together")
@pytest.mark.parametrize("text", [b"<!-- by Builder -->", b"<!-- ask Janette -->"])
def test_one_part_of_the_git_name_is_refused(world, text):  # noqa: F811
    quiet_host(world)
    git_user(world, "Janette Builder")
    _set_content(world, rel_of(world, ".xml"), text)
    assert _build(world)[0] == 2


@hole("Q4: letters outside a-z are compared as UTF-8 bytes, in one letter case only")
@pytest.mark.parametrize("data", ["JÖRG MÜLLER".encode(), "Jörg Müller".encode("latin-1"), "Jörg Müller".encode("utf-16-le")],
                         ids=["capitals", "latin-1", "utf-16"])
def test_a_name_with_other_letters_is_refused(world, data):  # noqa: F811
    quiet_host(world)
    git_user(world, "Jörg Müller")
    _set_content(world, rel_of(world, "link1.stl"), b"\0" + data + b"\0")
    assert _build(world)[0] == 2


@hole("Q5: a digit or letter directly beside the name hides it")
@pytest.mark.parametrize("data", [b"by janebuilder2 ", b"\x0bA\0" + "janebuilder".encode("utf-16-le")], ids=["digit after it", "UTF-16 after a letter"])
def test_a_name_with_a_neighbour_is_refused(world, data):  # noqa: F811
    quiet_host(world, login="janebuilder")
    _set_content(world, rel_of(world, "link1.stl"), b"\0" + data)
    assert _build(world)[0] == 2


def _zip(*members):
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for i, b in members:
            f.writestr(i, b)
    return z.getvalue()


@hole("Q6: only one layer of zip is opened. Other packed content is passed without a word")
@pytest.mark.parametrize("data", [gzip.compress(b"by janebuilder " * 9), _zip(("a.npz", _zip(("b.npy", b"by janebuilder " * 9))))], ids=["gzip", "zip in zip"])
def test_a_name_in_other_packed_content_is_refused(world, data):  # noqa: F811
    quiet_host(world, login="janebuilder")
    _set_content(world, rel_of(world, ".npz"), data)
    assert _build(world)[0] == 2


@hole("Q7: times and owner numbers inside a zip file (.npz) are not looked at")
def test_times_and_owner_numbers_inside_the_table_are_refused(world):  # noqa: F811
    quiet_host(world)
    i = zipfile.ZipInfo("rho.npy", (2026, 11, 20, 23, 14, 8))
    i.extra = b"ux\x0b\x00\x01\x04\xe8\x03\x00\x00\x04\xe8\x03\x00\x00"                        # Info-ZIP: uid 1000, gid 1000
    _set_content(world, rel_of(world, ".npz"), _zip((i, b"numbers")))
    assert _build(world)[0] == 2


@hole("Q8: more forms of local paths")
@pytest.mark.parametrize("text", [b"/users/jane/x", b"/media/jane/x", b"/Volumes/Work/x", b"/c/dev/robot/x", b"C:\\jane"])
def test_more_local_paths_are_refused(world, text):  # noqa: F811
    quiet_host(world)
    _set_content(world, rel_of(world, ".xml"), b"<!-- " + text + b" -->")
    assert _build(world)[0] == 2


# ----------------------------------------------------------------------------------------------------- builder: open licence entry
@hole("L1: the build neither stops for nor mentions the TODO licence entry. It stands in the notice inside the archive only")
def test_the_builder_says_that_a_licence_question_is_open(world, capsys):  # noqa: F811
    quiet_host(world)
    rc, _ = _build(world)
    got = capsys.readouterr()
    assert rc != 0 or "TODO" in got.out + got.err


@hole("L2: BUNDLE_MANIFEST.json gives BSD-3-Clause for the meshes without the open point that the notice explains")
def test_the_manifest_in_the_archive_does_not_say_more_than_the_notice(world):  # noqa: F811
    quiet_host(world)
    _, a = _build(world)
    with tarfile.open(a) as t:
        doc = json.loads(t.extractfile(f"{NAME}/{B.BUNDLE_MANIFEST}").read())
    assert "TODO" in json.dumps(doc["groups"]["xarm_ros2"]) + json.dumps(doc["groups"]["g2_meshes"])


def test_the_notice_names_every_modified_file_and_both_sources():
    doc = json.loads((Path(__file__).resolve().parents[1] / B.LIST_REL).read_text(encoding="utf-8"))
    part = B.NOTICE_TEXT.split("2. MODIFIED FILES (9)")[1].split("3. OWN FILE")[0]
    assert all(f["path"].rsplit("/", 1)[1] in part for f in doc["files"] if f["kind"] == "modified")
    assert "TODO: License declaration" in B.NOTICE_TEXT and all(c in B.NOTICE_TEXT for c in ("370c43965323", "ac736c92b02d"))
