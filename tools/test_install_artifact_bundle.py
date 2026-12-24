"""Tests of tools/install_artifact_bundle.py, and of the archive of tools/build_artifact_bundle.py as a reader gets it.

Made-up files only: a synthetic repository holds a few bytes at each of the 35 real paths, the archive is built from it,
and it is installed into a synthetic clone. No real robot file, no MuJoCo, no network. Run (repository root):
  python -B -m pytest -q -p no:cacheprovider tools/test_build_artifact_bundle.py tools/test_install_artifact_bundle.py
"""
from __future__ import annotations

import ast
import gzip
import io
import json
import shutil
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_artifact_bundle as B  # noqa: E402
import install_artifact_bundle as I  # noqa: E402
from test_build_artifact_bundle import _git, _sha, _tree, _write  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL = json.loads((REPO_ROOT / B.LIST_REL).read_text(encoding="utf-8"))
V = "v0.0.1"
NAME = f"rubiknetic-artifacts-{V}"


@pytest.fixture()
def world(tmp_path, monkeypatch):
    """The maintainer's tree with 35 made-up files, and a clone of it (which lacks them)."""
    repo = tmp_path / "maintainer"
    repo.mkdir()
    _git(repo, "init", "-q")
    lic = {B.SHA_MEN_LIC: b"made-up licence A\n", B.SHA_XR2_LIC: b"made-up licence B\n"}
    files, licences = [], []
    for i, f in enumerate(REAL["files"]):
        data = b"\x00made-up %d" % i if f["path"].endswith((".stl", ".npz")) else b"made-up text %d\n" % i
        _write(repo, f["path"], data)
        files.append({**f, "size": len(data), "sha256": _sha(data)})
    for f in REAL["licences"]:
        data = lic[f["sha256"]]
        _write(repo, f["path"], data)
        licences.append({"path": f["path"], "size": len(data), "sha256": _sha(data)})
    _write(repo, B.LIST_REL, json.dumps({"files": files, "licences": licences}).encode())
    man = json.dumps({"commit": "synthetic", "artifacts": {f["path"]: f["sha256"] for f in files}}).encode()
    for rel in (B.MANIFEST_REL, *B.CROSS_MANIFESTS):
        _write(repo, rel, man)
    _write(repo, "LICENSE", b"synthetic Apache text\n")
    _write(repo, "NOTICE", b"synthetic notice\n")
    _write(repo, ".gitignore", b"third_party_cad/\nexperiments/*/results/tables/\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "release")
    groups = tuple({**g, "licence_files": tuple((p, s and _sha(lic[s])) for p, s in g["licence_files"])}
                   for g in B.GROUPS)
    monkeypatch.setattr(B, "GROUPS", groups)
    monkeypatch.setattr(B, "LIST_FILE", repo / B.LIST_REL)
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "-q", str(repo), str(clone))
    assert not (clone / "third_party_cad").exists()
    return {"repo": repo, "clone": clone, "tmp": tmp_path, "files": files, "licences": licences, "mp": monkeypatch}


def _build(w, out="pkg", *extra):
    rc = B.main(["--repo", str(w["repo"]), "--manifest-rev", "HEAD", "--write", "--version", V, "--out",
                 str(w["tmp"] / out), *extra])
    return rc, w["tmp"] / out / f"{NAME}.tar.gz"


def _install(w, *args):
    return I.main(["--repo", str(w["clone"]), *map(str, args)])


def _repack(w, src: Path, change) -> Path:
    """A changed copy of the archive: ``change`` gets and returns [(TarInfo, bytes)]."""
    with tarfile.open(src) as t:
        items = [(m, t.extractfile(m).read()) for m in t]
    out = w["tmp"] / "changed.tar.gz"
    with tarfile.open(out, "w:gz") as t:
        for m, b in change(items):
            m.size = len(b) if m.isreg() else 0
            t.addfile(m, io.BytesIO(b))
    return out


# ---------------------------------------------------------------- the archive

def test_archive_is_reproducible_and_holds_exactly_the_listed_files(world, capsys):
    rc, a = _build(world)
    assert rc == 0, capsys.readouterr().out
    rc2, b = _build(world, "again")
    assert rc2 == 0 and a.read_bytes() == b.read_bytes()
    assert Path(f"{a}.sha256").read_text() == f"{_sha(a.read_bytes())}  {a.name}\n"
    head = a.read_bytes()[:10]
    assert head[3] == 0 and head[4:8] == b"\0\0\0\0"                      # no file name and no time in the gzip header
    when = int(_git(world["repo"], "log", "-1", "--format=%ct"))
    with tarfile.open(a) as t:
        ms = t.getmembers()
        doc = json.loads(t.extractfile(f"{NAME}/{B.BUNDLE_MANIFEST}").read())
        notice = t.extractfile(f"{NAME}/{B.BUNDLE_NOTICE}").read().decode()
    names = [m.name for m in ms]
    want = {f["path"] for f in world["files"] + world["licences"]} | set(I.NOTES)
    assert names == sorted(names) and set(names) == {f"{NAME}/{r}" for r in want} and len(names) == 43
    assert {(m.uid, m.gid, m.uname, m.gname, m.mtime, m.mode, m.type) for m in ms} == {
        (0, 0, "", "", when, 0o644, tarfile.REGTYPE)}
    assert len(doc["files"]) == 42 and doc["version"] == V and doc["manifest"] == B.MANIFEST_REL
    assert notice.startswith(f"Rubiknetic {V}: ") and "MODIFIED FILES" in notice and "3 mm longer" in notice
    raw = gzip.decompress(a.read_bytes())
    assert str(world["tmp"]).encode() not in raw and b"maintainer" not in raw and B.leak(raw) is None


def test_manifest_file_option_is_for_dry_runs_and_leaves_no_local_path(world, capsys):
    man = world["tmp"] / "somewhere" / "MANIFEST.json"
    man.parent.mkdir()
    shutil.copyfile(world["repo"] / B.MANIFEST_REL, man)
    rc, a = _build(world, "pkg", "--manifest", str(man))
    assert rc == 1 and not a.parent.exists() and "dry runs only" in capsys.readouterr().err
    pl = world["tmp"] / "plan.json"
    assert B.main(["--repo", str(world["repo"]), "--manifest", str(man), "--json", str(pl)]) == 0
    assert json.loads(pl.read_text())["manifest"] == "MANIFEST.json" and "somewhere" not in pl.read_text()


def test_a_changed_file_is_refused(world, capsys):
    rel = world["files"][5]["path"]
    data = (world["repo"] / rel).read_bytes()
    (world["repo"] / rel).write_bytes(data[:-1] + b"?")                    # same size, other content
    rc, a = _build(world)
    assert rc == 2 and not a.parent.exists() and f"SHA_MISMATCH: {rel}" in capsys.readouterr().out


def test_a_pilot_manifest_with_another_checksum_is_refused(world, capsys):
    p = world["repo"] / B.CROSS_MANIFESTS[1]
    doc = json.loads(p.read_text())
    rel = world["files"][0]["path"]
    doc["artifacts"][rel] = "0" * 64
    p.write_text(json.dumps(doc))
    _git(world["repo"], "commit", "-qam", "other pilot")
    rc, a = _build(world)
    assert rc == 2 and not a.parent.exists() and f"{B.CROSS_MANIFESTS[1]}: {rel}" in capsys.readouterr().out


def test_grabcad_content_under_an_innocent_name_is_refused(world, capsys):
    f = world["files"][3]
    world["mp"].setattr(B, "DENY_SHA256", {f["sha256"]: "GrabCAD cube, made up"})
    rc, a = _build(world)
    assert rc == 2 and not a.parent.exists() and f"DENY (GrabCAD cube, made up): {f['path']}" in capsys.readouterr().out


def _set_content(w, rel: str, data: bytes) -> None:
    """The same new content in the file, the list and all manifests, committed."""
    (w["repo"] / rel).write_bytes(data)
    doc = json.loads((w["repo"] / B.LIST_REL).read_text())
    next(f for f in doc["files"] if f["path"] == rel).update(size=len(data), sha256=_sha(data))
    (w["repo"] / B.LIST_REL).write_text(json.dumps(doc))
    for m in (B.MANIFEST_REL, *B.CROSS_MANIFESTS):
        d = json.loads((w["repo"] / m).read_text())
        d["artifacts"][rel] = _sha(data)
        (w["repo"] / m).write_text(json.dumps(d))
    _git(w["repo"], "commit", "-qam", "changed content")


@pytest.mark.parametrize("text", [b"made in /home/somebody/x", b"from /mnt/c/dev/x", b"C:\\Users\\somebody\\x"])
def test_a_local_path_inside_a_file_is_refused(world, capsys, text):
    rel = next(f["path"] for f in world["files"] if f["path"].endswith(".xml"))
    _set_content(world, rel, b"<!-- " + text + b" -->")
    rc, a = _build(world)
    assert rc == 2 and not a.parent.exists() and f"CONTAINS a local path: {rel}" in capsys.readouterr().out


def test_the_builders_user_name_inside_a_file_is_refused(world, capsys):
    rel = next(f["path"] for f in world["files"] if f["path"].endswith(".xml"))
    _set_content(world, rel, b"<!-- made by Jane.Builder -->")
    world["mp"].setattr(B.getpass, "getuser", lambda: "jane.builder")
    rc, a = _build(world)
    assert rc == 2 and not a.parent.exists() and "CONTAINS the login name" in capsys.readouterr().out


def test_a_list_that_differs_from_the_release_commit_is_refused(world, capsys):
    p = world["repo"] / B.LIST_REL
    p.write_text(p.read_text() + "\n")
    rc, a = _build(world)
    assert rc == 1 and not a.parent.exists() and "differs from the one at" in capsys.readouterr().err


@pytest.mark.parametrize("version", ["0.1.0", "v1", "v0.1.0/../x", ""])
def test_bad_version_refused(world, capsys, version):
    rc = B.main(["--repo", str(world["repo"]), "--manifest-rev", "HEAD", "--write", "--version", version, "--out",
                 str(world["tmp"] / "pkg")])
    assert rc == 1 and not (world["tmp"] / "pkg").exists() and "--version" in capsys.readouterr().err


# ---------------------------------------------------------------- installing

def test_install_check_and_repeat(world, capsys):
    _, a = _build(world)
    assert _install(world, "--check") == 2
    out = capsys.readouterr().out
    assert "0 of 35 files are there" in out and "MISSING (35)" in out and "no robot" not in out
    assert "robot simulations do not run" in out and "computes its own" in out and "release page" in out
    assert _install(world, a) == 0
    out = capsys.readouterr().out
    assert "SHA-256 as published" in out and "installed 39 file(s)" in out and "35 of 35 files" in out
    for f in world["files"] + world["licences"]:
        assert (world["clone"] / f["path"]).read_bytes() == (world["repo"] / f["path"]).read_bytes()
    assert _git(world["clone"], "status", "--porcelain") == ""              # git ignores all of it
    assert not (world["clone"] / B.BUNDLE_NOTICE).exists()
    before = {p: p.stat().st_mtime_ns for p in world["clone"].rglob("*") if p.is_file()}
    assert _install(world, a) == 0 and "installed 0 file(s); 39 were there" in capsys.readouterr().out
    assert {p: p.stat().st_mtime_ns for p in before} == before
    assert _install(world, "--check") == 0


def test_only_missing_files_are_written(world, capsys):
    _, a = _build(world)
    f = world["files"][7]
    p = _write(world["clone"], f["path"], (world["repo"] / f["path"]).read_bytes())
    t = p.stat().st_mtime_ns
    assert _install(world, a) == 0 and p.stat().st_mtime_ns == t
    assert "installed 38 file(s); 1 were there already" in capsys.readouterr().out


@pytest.mark.parametrize("same_size", [True, False])
def test_a_different_file_stops_everything(world, capsys, same_size):
    _, a = _build(world)
    f = world["files"][7]
    mine = b"#" * (f["size"] if same_size else f["size"] + 1)
    p = _write(world["clone"], f["path"], mine)
    before = _tree(world["clone"])
    assert _install(world, a) == 2
    out = capsys.readouterr().out
    assert "NOTHING INSTALLED" in out and "DIFFERENT" in out and f["path"] in out
    assert _tree(world["clone"]) == before and p.read_bytes() == mine


def test_a_different_licence_file_stops_everything(world, capsys):
    _, a = _build(world)
    _write(world["clone"], world["licences"][0]["path"], b"mine")
    before = _tree(world["clone"])
    assert _install(world, a) == 2 and _tree(world["clone"]) == before
    assert f"licence file: {world['licences'][0]['path']}" in capsys.readouterr().out


def _add(name, data=b"x", kind=tarfile.REGTYPE, link=""):
    def change(items):
        m = tarfile.TarInfo(name)
        m.type, m.linkname = kind, link
        return [*items, (m, data)]
    return change


def _alter(items):
    i = next(i for i, (m, _) in enumerate(items) if m.name.endswith("link1.stl"))
    m, b = items[i]
    items[i] = (m, b[:-1] + b"?")
    return items


@pytest.mark.parametrize("change,why", [
    (_alter, "wrong SHA-256"),
    (lambda it: [x for x in it if not x[0].name.endswith("link1.stl")], "incomplete"),
    (lambda it: [*it, it[-1]], "twice"),
    (_add(f"{NAME}/README.txt"), "does not belong"),
    (_add(f"{NAME}/../outside.txt"), "does not belong"),
    (_add("../outside.txt"), "unexpected entry"),
    (_add("/tmp_outside.txt"), "unexpected entry"),
    (_add(f"{NAME}/third_party_cad/robot/link", b"", tarfile.SYMTYPE, "/etc"), "unexpected entry"),
    (_add(f"{NAME}/dir", b"", tarfile.DIRTYPE), "unexpected entry"),
], ids=["altered", "incomplete", "twice", "extra", "dotdot", "dotdot-top", "absolute", "symlink", "folder"])
def test_a_changed_archive_is_refused(world, capsys, change, why):
    _, a = _build(world)
    bad = _repack(world, a, change)
    before = _tree(world["clone"])
    assert _install(world, bad) == 1
    err = capsys.readouterr().err
    assert why in err and "nothing installed" in err
    assert _tree(world["clone"]) == before and not (world["tmp"] / "outside.txt").exists()


def test_damaged_download_and_wrong_checksum_are_refused(world, capsys):
    _, a = _build(world)
    before = _tree(world["clone"])
    good = a.read_bytes()
    a.write_bytes(good[:-40])
    assert _install(world, a) == 1 and "published SHA-256" in capsys.readouterr().err
    Path(f"{a}.sha256").unlink()
    for bad in (good[:-40], good[: len(good) // 2], good[:200] + b"\xff" * 50 + good[250:], b"not an archive"):
        a.write_bytes(bad)
        rc = _install(world, a)
        assert rc == 1 and "nothing installed" in capsys.readouterr().err
    a.write_bytes(good)
    assert _install(world, a, "--sha256", "0" * 64) == 1
    assert _tree(world["clone"]) == before
    capsys.readouterr()
    assert _install(world, a) == 0 and "not checked" in capsys.readouterr().out


def test_a_linked_folder_in_the_clone_is_not_followed(world, capsys):
    _, a = _build(world)
    target = world["tmp"] / "elsewhere"
    target.mkdir()
    try:
        (world["clone"] / "third_party_cad").symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")
    assert _install(world, a) == 2 and list(target.iterdir()) == []
    assert "NOTHING INSTALLED" in capsys.readouterr().out


def test_calls_that_make_no_sense_are_refused(world, capsys):
    _, a = _build(world)
    assert _install(world) == 1 and _install(world, a, "--check") == 1
    assert _install(world, world["tmp"] / "none.tar.gz") == 1
    assert I.main(["--repo", str(world["tmp"]), "--check"]) == 1
    assert "does not look like a complete Rubiknetic clone" in capsys.readouterr().err
    p = world["clone"] / I.SCORED_MANIFEST
    doc = json.loads(p.read_text())
    doc["artifacts"][world["files"][0]["path"]] = "0" * 64
    p.write_text(json.dumps(doc))
    assert _install(world, a) == 1 and "contradicts itself" in capsys.readouterr().err


def test_installer_needs_only_the_standard_library_and_no_network():
    mods = set()
    for node in ast.walk(ast.parse(Path(I.__file__).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    assert mods <= set(sys.stdlib_module_names)
    assert not mods & {"socket", "urllib", "http", "ftplib", "smtplib", "ssl", "subprocess"}


# ---------------------------------------------------------------- after the independent review (2026-12-23)

def test_refused_names_are_searched_and_never_shown_or_stored(world, capsys):
    rel = next(f["path"] for f in world["files"] if f["path"].endswith("link1.stl"))
    _set_content(world, rel, b"\0\0solid by WORKSHOP_owner\0")
    assert _build(world)[0] == 0
    pl = world["tmp"] / "plan.json"
    capsys.readouterr()
    assert B.main(["--repo", str(world["repo"]), "--manifest-rev", "HEAD", "--refuse-name", "Workshop Owner", "--json", str(pl)]) == 2
    out = "".join(capsys.readouterr())
    assert f"CONTAINS a name given with --refuse-name: {rel}" in out
    assert "workshop" not in (out + pl.read_text()).lower()
    for bad in ("ab", " root "):
        assert B.main(["--repo", str(world["repo"]), "--manifest-rev", "HEAD", "--refuse-name", bad]) == 1


def test_names_of_commit_authors_are_searched(world):
    """WSL often knows no git name of its own; the commits of the repository do."""
    _git(world["repo"], "-c", "user.name=Jane Builder", "-c", "user.email=12+jb-dev@example.invalid", "commit", "-q", "--allow-empty",
         "-m", "x", "--author=Other Person <other.person@example.invalid>")
    for text in (b"janebuilder", b"JB-dev", b"other_person"):
        _set_content(world, next(f["path"] for f in world["files"] if f["path"].endswith(".xml")), b"<!-- " + text + b" -->")
        assert _build(world)[0] == 2, text


@pytest.mark.parametrize("ok", [b"https://github.com/x/y", b"a:b/c", b"meshes/xarm7_1305/visual/link1.stl", b"\\n", b"1:/2"])
def test_ordinary_text_is_not_a_local_path(ok):
    assert B.leak(ok) is None


def test_notice_names_every_modified_file_and_the_todo_entry():
    for f in REAL["files"]:
        if f["kind"] == "modified":
            assert Path(f["path"]).name in B.NOTICE_TEXT
    for part in ("<license>TODO: License declaration</license>", "370c43965323c0944b433b202aac5058b5f907a9",
                 "ac736c92b02de7ca7e0be6f737d77d46707464d8", "10 to 50 N", "85 mm", "3 mm longer"):
        assert part in B.NOTICE_TEXT


def _full_disk(w, at: int):
    real, n = Path.open, []

    def full(self, mode="r", *x, **k):
        if mode == "xb":
            n.append(self)
            if len(n) == at:
                raise OSError(28, "No space left on device")
        return real(self, mode, *x, **k)
    w["mp"].setattr(Path, "open", full)


def test_a_full_disk_leaves_nothing_behind_and_has_its_own_exit_code(world, capsys):
    _, a = _build(world)
    f = world["files"][0]
    mine = _write(world["clone"], f["path"], (world["repo"] / f["path"]).read_bytes())
    before = _tree(world["clone"])
    _full_disk(world, 5)
    assert _install(world, a) == 3
    err = capsys.readouterr().err
    assert "WRITING FAILED" in err and "No space left" in err and "Nothing of this run is left" in err
    assert _tree(world["clone"]) == before and mine.exists()               # the reader's own file stays


def test_files_that_cannot_be_removed_again_are_named(world, capsys):
    _, a = _build(world)
    _full_disk(world, 4)
    real, stuck = Path.unlink, sorted(f["path"] for f in world["files"] + world["licences"])[1]

    def unlink(self, *x, **k):
        if str(self).endswith(stuck):
            raise PermissionError(13, "no")
        return real(self, *x, **k)
    world["mp"].setattr(Path, "unlink", unlink)
    assert _install(world, a) == 3
    err = capsys.readouterr().err
    assert "These 1 file(s)" in err and stuck in err
    assert [f["path"] for f in world["files"] + world["licences"] if (world["clone"] / f["path"]).exists()] == [stuck]


def test_a_link_that_appears_while_installing_is_not_followed(world, capsys):
    """The place is looked at again just before every write."""
    _, a = _build(world)
    real, n = I.stays_inside, []

    def flips(repo, p):
        n.append(p)
        return real(repo, p) and len(n) <= 39 + 3                          # 39 looks before, then the writing starts
    world["mp"].setattr(I, "stays_inside", flips)
    before = _tree(world["clone"])
    assert _install(world, a) == 3 and _tree(world["clone"]) == before
    assert "leads out of the clone" in capsys.readouterr().err


@pytest.mark.skipif(sys.platform != "win32", reason="junctions exist on Windows only")
def test_a_windows_junction_is_not_followed(world, capsys):
    import _winapi
    _, a = _build(world)
    target = world["tmp"] / "elsewhere"
    target.mkdir()
    _winapi.CreateJunction(str(target), str(world["clone"] / "third_party_cad"))
    assert _install(world, a) == 2 and list(target.iterdir()) == []
    assert "NOTHING INSTALLED" in capsys.readouterr().out


def test_a_link_that_is_symlink_does_not_see_is_not_followed(world, capsys):
    """What a junction looks like to Python: the folder leads elsewhere, but is_symlink() says no."""
    _, a = _build(world)
    target = world["tmp"] / "elsewhere"
    target.mkdir()
    try:
        (world["clone"] / "third_party_cad").symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")
    world["mp"].setattr(Path, "is_symlink", lambda self: False)
    assert _install(world, a) == 2 and list(target.iterdir()) == []
    assert "NOTHING INSTALLED" in capsys.readouterr().out


def test_a_wrong_file_that_appears_while_installing_stops_the_run_and_stays(world, capsys):
    _, a = _build(world)
    order = sorted(f["path"] for f in world["files"] + world["licences"])
    real, theirs = Path.open, world["clone"] / order[4]

    def opened(self, mode="r", *x, **k):
        if mode == "xb" and self == theirs and not theirs.exists():
            theirs.write_bytes(b"another file")
        return real(self, mode, *x, **k)
    world["mp"].setattr(Path, "open", opened)
    assert _install(world, a) == 3 and "Nothing of this run is left" in capsys.readouterr().err
    world["mp"].setattr(Path, "open", real)
    assert theirs.read_bytes() == b"another file"
    assert [r for r in order if (world["clone"] / r).exists()] == [order[4]]
