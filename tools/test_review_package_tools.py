"""Independent review of the release package tools at 74cec067 (2026-12-23): attack cases by the reviewer. Made-up files only.

Each test states what SHOULD hold. A strict xfail marks a case that gets through today; it turns red once the tool is fixed.
Findings: docs/release/REVIEW_PACKAGE_TOOLS_2026-12-23.md. Run (repository root, WSL):
  python -B -m pytest -q -p no:cacheprovider tools/test_review_package_tools.py
"""
from __future__ import annotations

import gzip
import io
import json
import random
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_artifact_bundle as B  # noqa: E402
import install_artifact_bundle as I  # noqa: E402
from test_build_artifact_bundle import _git, _sha, _tree  # noqa: E402
from test_install_artifact_bundle import NAME, _add, _build, _install, _repack, _set_content, world  # noqa: E402, F401


def hole(finding):
    return pytest.mark.xfail(strict=True, reason=finding)


def rel_of(w, end):
    return next(f["path"] for f in w["files"] if f["path"].endswith(end))


# ------------------------------------------------------------------------------------------------------------ builder
def test_two_listed_files_exchanged_are_refused(world, capsys):  # noqa: F811
    a, b = (world["repo"] / world["files"][i]["path"] for i in (3, 4))
    x, y = a.read_bytes(), b.read_bytes()
    a.write_bytes(y)
    b.write_bytes(x)
    rc, out = _build(world)
    assert rc == 2 and not out.parent.exists()


@hole("P1: the user name is not looked for in a file that holds a zero byte, so in no mesh and no table")
def test_the_builders_user_name_in_a_mesh_header_is_refused(world):  # noqa: F811
    _set_content(world, rel_of(world, "link1.stl"), b"solid by Jane.Builder\0" + b"\0" * 58)
    world["mp"].setattr(B.getpass, "getuser", lambda: "jane.builder")
    assert _build(world)[0] == 2


@hole("P1: only the login name of the shell is looked for. In WSL that is not the Windows name, the git name or the e-mail address")
@pytest.mark.parametrize("text", [b"<!-- by Jane Builder -->", b"<!-- jane@example.org -->", b"<!-- saved on JANES-LAPTOP -->"])
def test_the_git_name_mail_and_computer_name_are_refused(world, monkeypatch, text):  # noqa: F811
    _git(world["repo"], "config", "user.name", "Jane Builder")
    _git(world["repo"], "config", "user.email", "jane@example.org")
    monkeypatch.setattr("socket.gethostname", lambda: "JANES-LAPTOP")
    world["mp"].setattr(B.getpass, "getuser", lambda: "worker")
    _set_content(world, rel_of(world, ".xml"), text)
    assert _build(world)[0] == 2


@hole("P2: forms of a local path that LOCAL_PATH does not know")
@pytest.mark.parametrize("text", [b"D:/work/robot/x", b"C:/dev/robot/x", b"E:\\cad\\robot", b"\\\\server\\share\\robot", b"/root/robot/x",
                                  "C:\\Users\\jane\\x".encode("utf-16-le")])
def test_other_local_paths_are_refused(world, text):  # noqa: F811
    _set_content(world, rel_of(world, ".xml"), b"<!-- " + text + b" -->")
    assert _build(world)[0] == 2


@hole("P2: the packed members of the .npz table are not opened")
def test_a_local_path_inside_the_table_is_refused(world):  # noqa: F811
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.writestr("note.npy", b"made in /home/jane/x " * 20)
    _set_content(world, rel_of(world, ".npz"), z.getvalue())
    assert _build(world)[0] == 2


@hole("P3: --write takes any run manifest given with --manifest and then compares with no committed one")
def test_an_archive_is_not_written_from_a_manifest_outside_git(world):  # noqa: F811
    rel = rel_of(world, "link1.stl")
    old = {m: (world["repo"] / m).read_bytes() for m in (B.MANIFEST_REL, *B.CROSS_MANIFESTS)}
    _set_content(world, rel, b"\0another version")
    mine = world["tmp"] / "MANIFEST.json"
    mine.write_bytes((world["repo"] / B.MANIFEST_REL).read_bytes())
    for m, b in old.items():                                                     # the scored manifests keep the right value
        (world["repo"] / m).write_bytes(b)
    _git(world["repo"], "commit", "-qam", "list wrong, manifests right")
    assert _build(world)[0] == 2                                                 # the normal way refuses
    assert _build(world, "pkg2", "--manifest", str(mine))[0] != 0


# ---------------------------------------------------------------------------------------------------------- installer
@pytest.mark.parametrize("name", [
    f"{NAME}/THIRD_PARTY_CAD/robot/g2_meshes/LICENSE", f"{NAME}/third_party_cad\\robot\\g2_meshes\\LICENSE", f"{NAME}/third_party_cad/robot/g2_meshes/LICENSE.",
    f"{NAME}/third_party_cad/robot/g2_meshes/LICENSE ", f"{NAME}/third_party_cad/robot/g2_meshes/LICENSE:x", f"{NAME}/third_party_cad//robot/g2_meshes/LICENSE",
    f"{NAME}/./third_party_cad/robot/g2_meshes/LICENSE", f"{NAME}/C:/x", f"{NAME}//etc/x", "C:/x/y", "\\\\server\\share\\x", f"{NAME}\\x/y", NAME])
def test_names_that_windows_or_linux_could_bend_are_refused(world, name):  # noqa: F811
    _, a = _build(world)
    bad, before = _repack(world, a, _add(name)), _tree(world["tmp"])
    assert _install(world, bad) == 1 and _tree(world["tmp"]) == before


@pytest.mark.parametrize("kind", [tarfile.LNKTYPE, tarfile.SYMTYPE, tarfile.CHRTYPE, tarfile.FIFOTYPE, tarfile.CONTTYPE])
def test_a_listed_name_as_a_link_or_device_is_refused(world, kind):  # noqa: F811
    _, a = _build(world)
    rel = rel_of(world, "link1.stl")

    def change(items):
        out = [x for x in items if not x[0].name.endswith(rel)]
        return _add(f"{NAME}/{rel}", b"", kind, "/etc/hostname")(out)
    before = _tree(world["clone"])
    assert _install(world, _repack(world, a, change)) == 1 and _tree(world["clone"]) == before


def test_a_long_name_header_cannot_move_a_file(world):  # noqa: F811
    """A harmless name in the plain header, another one in the extended (pax) header."""
    _, a = _build(world)

    def change(items):
        m = tarfile.TarInfo(f"{NAME}/{I.NOTES[0]}")
        m.pax_headers = {"path": f"{NAME}/../../outside.txt"}
        return [*items, (m, b"x")]
    before = _tree(world["tmp"])
    bad = _repack(world, a, change)
    assert _install(world, bad) == 1 and _tree(world["tmp"]) - before == {"changed.tar.gz"}


def test_damaged_headers_install_nothing_and_end_in_plain_words(world):  # noqa: F811
    """400 archives with a few changed bytes in the tar headers."""
    _, a = _build(world)
    raw, rng, before = gzip.decompress(a.read_bytes()), random.Random(1), _tree(world["clone"])
    with tarfile.open(a) as t:
        heads = [m.offset for m in t]
    codes, bad = set(), world["tmp"] / "damaged.tar.gz"
    for _ in range(400):
        x = bytearray(raw)
        for _ in range(rng.randint(1, 4)):
            x[rng.choice(heads) + rng.randrange(512)] = rng.randrange(256)
        if bytes(x) == raw:
            continue
        bad.write_bytes(gzip.compress(bytes(x), 1))
        world["mp"].setattr(I, "install", lambda *a: pytest.fail("reached the writing step") if _differs(bytes(x), raw) else 0)
        try:
            codes.add(I.main(["--repo", str(world["clone"]), str(bad)]))
        except Exception as e:  # noqa: BLE001
            codes.add(type(e).__name__)
    assert codes <= {1, 2} and _tree(world["clone"]) == before, codes


def _differs(x: bytes, raw: bytes) -> bool:
    """Name, size, type or content of an entry differs. (Owner and time fields are free: they are not used.)"""
    def view(b):
        with tarfile.open(fileobj=io.BytesIO(b)) as t:
            return [(m.name, m.size, m.isreg()) for m in t]
    return view(x) != view(raw)


@hole("I1: a full disk ends in a Python error with exit code 1, and the help says that 1 means nothing was installed")
def test_a_full_disk_is_reported_as_an_incomplete_installation(world, capsys):  # noqa: F811
    _, a = _build(world)
    real, n = Path.open, []

    def full(self, mode="r", *x, **k):
        if mode == "xb":
            n.append(self)
            if len(n) == 5:
                raise OSError(28, "No space left on device")
        return real(self, mode, *x, **k)
    world["mp"].setattr(Path, "open", full)
    try:
        rc = _install(world, a)
    except OSError:
        rc = "Python error"
    finally:
        world["mp"].setattr(Path, "open", real)
    assert sum((world["clone"] / f["path"]).exists() for f in world["files"] + world["licences"]) == 4       # really half installed
    assert rc == 2


def test_after_a_full_disk_a_second_run_finishes_and_overwrites_nothing(world):  # noqa: F811
    _, a = _build(world)
    f = world["files"][0]
    p = world["clone"] / f["path"]
    p.parent.mkdir(parents=True)
    p.write_bytes((world["repo"] / f["path"]).read_bytes())
    t = p.stat().st_mtime_ns
    assert _install(world, a) == 0 and p.stat().st_mtime_ns == t


@hole("I2: --check looks at the 35 files only. The licence texts that belong to them can be missing")
def test_check_names_a_missing_licence_file(world, capsys):  # noqa: F811
    _, a = _build(world)
    assert _install(world, a) == 0
    (world["clone"] / world["licences"][0]["path"]).unlink()
    capsys.readouterr()
    rc = _install(world, "--check")
    assert rc != 0 or "licence" in capsys.readouterr().out.lower()


@hole("I3: the paths of the clone's own list are not checked. The clone is trusted, so this is a second line of defence only")
def test_a_clone_list_with_a_path_outside_the_clone_is_refused(world):  # noqa: F811
    old, new = world["files"][0]["path"], "../outside.npz"
    for rel in (I.LIST_REL, I.SCORED_MANIFEST):
        p = world["clone"] / rel
        p.write_text(p.read_text().replace(old, new))
    _, a = _build(world)

    def change(items):
        for m, _ in items:
            if m.name.endswith(old):
                m.name = f"{NAME}/{new}"
        return items
    rc = _install(world, _repack(world, a, change))
    assert rc == 1 and not (world["tmp"] / "outside.npz").exists()


def test_the_committed_list_has_plain_paths_and_the_known_counts():
    doc = json.loads((Path(__file__).resolve().parents[1] / B.LIST_REL).read_text(encoding="utf-8"))
    paths = [f["path"] for f in doc["files"]]
    assert len(paths) == len({p.lower() for p in paths}) == 35 and all(p.isascii() and "\\" not in p and ".." not in p and p[0] != "/" for p in paths)
    assert [sum(f["kind"] == k for f in doc["files"]) for k in ("upstream", "modified", "own")] == [25, 9, 1]
    assert all(B.classify(p)["rule"] == "ALLOW" for p in paths) and not {f["sha256"] for f in doc["files"]} & set(B.DENY_SHA256)
