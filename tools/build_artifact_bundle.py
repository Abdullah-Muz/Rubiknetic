#!/usr/bin/env python3
"""Release package with the 35 files a public clone lacks (robot model and one magnet table; P-213 (2)).

A public clone has no robot model and no near-field magnet table: both are git-ignored. This tool packs exactly the 35
files named one by one in tools/artifact_bundle_files.json into a reproducible .tar.gz for a GitHub release. It never
uploads anything, has no network code, writes nothing into a repository and never changes its inputs. The reader's
side is tools/install_artifact_bundle.py. Instructions: docs/release/PACKAGE_MAINTAINER.md.

What it refuses (exit 2; nothing is written):
  - a file that is not on the list (there are no wildcards), or a listed file that the run manifest does not name;
  - a listed file that is tracked in git (these files are never committed);
  - DENY: UFACTORY STEP files and everything derived from them, the GrabCAD cube and its derivatives, and secrets, by
    path (DENY_GLOBS) and by content (DENY_SHA256, so a renamed copy is refused too);
  - a file whose size or SHA-256 differs from the list, from the scored G2 run manifest (the default --manifest), or
    from the G4 pilot manifests in CROSS_MANIFESTS;
  - a missing or different licence file of a source group;
  - a file (meshes and the table included) with a local path or a private name in it: the login, the computer name, the git
    name and e-mail address, the authors of the last 50 commits, and every name given with --refuse-name; first and family
    name also one by one; packed content inside a file and file times or owner numbers inside an .npz are refused too.
What --write needs besides (exit 1 without it; a dry run only says what is missing):
  - at least one --refuse-name (no place holder of the manual), a login that the system knows (what the shell says is searched
    for as well), a computer name, and git's user.name and user.email; names in old commits are searched for in addition;
  - --short-names-not-searched-accepted, if one of these names has fewer than four letters or is a common word like "user";
  - --licence-entry-open-accepted. Two licence points are open (OPEN_LICENCE); the project owner decides, not this tool;
  - a reader's page (READER_PAGE) at --tracked-rev that says it is ready, with the line "**Released: <version>**", and holds no
    sentence of its note "Not available yet" any more;
  - --tracked-rev is the commit that is checked out, and origin/main holds it, as far as this copy knows (no network is used);
  - the repository that this tool stands in. Switches must be written out in full; GIT_* variables of the shell are ignored.
What the search does not see: a name nobody told it, a part of a name inside a longer word or under four letters (the whole
name is searched for), letters exchanged for others (ue for u with dots), packed content that does not stand at the
beginning of a file, text inside pictures, letters outside a-z written as escapes (JSON, XML) or in other encodings (cp1251).
Default: a dry run that lists the files. Only --write makes an archive, in a folder outside every git working tree:
  <out>/rubiknetic-artifacts-<version>.tar.gz and <the same>.sha256
The archive holds the 35 files, the licence texts, BUNDLE_NOTICE.txt and BUNDLE_MANIFEST.json (sizes, SHA-256). Entries
are sorted, with the commit time of --tracked-rev, uid and gid 0, no user names, and a gzip header without name or time.
The same commit, version and Python/zlib give the same bytes.

Usage (WSL project venv or any Python 3.10+ with git; standard library only):
  python -B tools/build_artifact_bundle.py --source-root <main tree> [--list]
  python -B tools/build_artifact_bundle.py --source-root <main tree> --manifest-rev v0.1.0 --tracked-rev v0.1.0 \\
      --write --version v0.1.0 --out <folder outside git> --refuse-name <name> --licence-entry-open-accepted
Options:
  --refuse-name NAME   a private name that must not be in the package (repeatable; not printed, not stored)
  --manifest PATH      a run MANIFEST.json instead of the scored one (dry run only; no comparison with the others)
  --manifest-rev REV   git revision the manifests are read from (default main)
  --repo PATH          the repository whose git decides "tracked" (dry run only; default: this file's repository)
  --tracked-rev REV    release commit: tracked files, licence, notice and entry times come from it (default HEAD)
  --source-root PATH   working folder that holds the git-ignored files (read only; default --repo)
  --json PATH          also write the dry-run plan as JSON (refused inside a git working tree)
Exit codes: 0 ok; 1 refused (bad arguments; output exists or lies inside a git working tree); 2 a problem with a file,
a licence or a manifest, or git failed.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import fnmatch  # noqa: E402
import getpass  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
import html  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import socket  # noqa: E402  (only gethostname(): no connection is made)
import struct  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
import unicodedata  # noqa: E402
import zipfile  # noqa: E402
import zlib  # noqa: E402
from pathlib import Path  # noqa: E402

DEFAULT_REPO = Path(__file__).resolve().parents[1]
LIST_REL = "tools/artifact_bundle_files.json"
LIST_FILE = DEFAULT_REPO / LIST_REL
MANIFEST_REL = "experiments/E8_scored_g2/results/MANIFEST.json"                    # the scored G2 run (128/128, P-144)
CROSS_MANIFESTS = ("experiments/E9_scored_g4/pilot_d10/run/results/MANIFEST.json",
                   "experiments/E9_scored_g4/pilot_r2/run/results/MANIFEST.json")  # unscored pilots, same inputs
BUNDLE_MANIFEST = "BUNDLE_MANIFEST.json"
BUNDLE_NOTICE = "BUNDLE_NOTICE.txt"
READER_PAGE = "docs/release/PACKAGE_INSTALL.md"
NOT_YET = "Not available yet"                   # the note on the reader's page until there is a release, and all its sentences:
NOTE_SENTENCES = ("not available yet", "there is no release and no download today", "this page describes how it will work")
RELEASED = "**Released: {}**"                   # the line that says the page is ready; with --write its version has to be --version
REMOTE_MAIN = "refs/remotes/origin/main"        # what this copy knows of the public main branch (this tool never asks the network)
VERSION_RE = re.compile(r"v\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?")

DENY_GLOBS = ("third_party_cad/robot/g2_step_derived/*", "*/ufactory_g2_step/*", "*.step", "*.STEP", "*.stp",
              "*.STP", "*.glb", "*.snapshot.*.zip", "*Assembled_Rubiks_Cube*", "*m3_hulls*", ".env", ".env.*",
              "*/.env", "*.pem", "*.key")
DENY_SHA256 = {     # contents that must never be shipped, whatever they are called (files on the maintainer's disk)
    "8fb522f97fb3eaf7a956c84752351cce4ec82096663e6d8ef546643768e5f9e2": "GrabCAD cube, download",
    "d85014d2d6f62568ca0cc09ba9cd75d8ea6de91e6b3b20afebca78d01f577dbf": "GrabCAD cube, glb",
    "26641fc6db4cdb1923e723f3b32dee5714f0ca3bf609d4da3b8f3f8a7a0ff6f1": "GrabCAD cube, hulls",
    "aaf400e84873643aefbefd04ec7b38709f9945d1ccbde23071192ebc65ea6446": "GrabCAD cube, hulls",
    "04c3d5e57a0f78f62cb257615502579b748c4c7d99a7ed472635e57319aa3860": "GrabCAD cube, hulls",
    "74f0b0743cb136c6cd6f4e805159853e4d13ba54f028998726b7bcbd4f75bf59": "UFACTORY G2 STEP, zip",
    "75ffdafc34bcb20c7fcc641c251a2037c83a3f6f93318e3834be9759cf7b57f4": "UFACTORY G2 STEP, zip",
    "24b69dc52369f06801ae10d670a26b6dac6cad0d52f10a9cd239bea20df4ab52": "UFACTORY G2 STEP",
    "5451f1d0bcd3b5eec27c71c6096510cb05ea1f2a2d67725fb92b0bfd82ee6cf6": "UFACTORY G2 STEP",
    "7ec68ef9092058f4ada63fe2c75ec7afe0e019fabc0c3b2aeaedf28bc98b244d": "derived from UFACTORY STEP",
    "154170b6019e5f08bca605208a58943a79d27547eb2a3a3164d15e7f8605ec22": "derived from UFACTORY STEP",
    "a65e2c4964dba1cf052c672c765e094d5b0487ac4d4d71479b9a349371ebb35d": "derived from UFACTORY STEP",
}
LOCAL_PATH = re.compile(        # home folders, mounted disks, X:\name or X:/dir/, \\server\share, /c/dir/ of Git Bash
    rb"/home/[A-Za-z0-9]|/root/[A-Za-z0-9]|/mnt/[a-z]/|/Users/[A-Za-z0-9]|(?<!\w)(?i:/users/|/media/|/volumes/)[A-Za-z0-9]"
    rb"|(?<![\w./])/[A-Za-z]/[\w.-]{2,}/|(?<![A-Za-z0-9])[A-Za-z]:(?:[\\/]{1,2}[\w .-]{2,}[\\/]|\\{1,2}[A-Za-z][\w.-]{3,})"
    rb"|\\\\[\w.-]{2,}\\{1,2}[\w.$-]{2,}")
ZIP = b"PK\x03\x04"
PACKED = (ZIP, b"\x1f\x8b\x08", b"BZh", b"\xfd7zXZ\0", b"\x28\xb5\x2f\xfd", b"7z\xbc\xaf\x27\x1c", b"Rar!\x1a\x07")  # by their first bytes
GENERIC_NAMES = {"root", "user", "admin", "ubuntu", "localhost", "noreply", "github"}     # too common to look for
PLACE_HOLDERS = {"first and family name", "first and last name", "firstname lastname", "first last", "first name last name", "full name",
                 "your name", "your full name", "name", "you", "your email", "email"}    # of the manual, of git's help and the like; any name with "login" too
UNZIP_MAX = 100_000_000                     # bytes

MEN_LIC = "third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE"
XR2_LIC = "third_party_cad/robot/src/xarm_ros2/LICENSE"
SHA_MEN_LIC = "4fe659325706d0fc41592c8743d085a0bdf778056249f2a108943d22be916fb2"   # 1,522 bytes
SHA_XR2_LIC = "685e81e0cd30124e24e834ea2bf39bfead4efc9907d021bc9d1ae0f2dcea1431"   # 1,538 bytes
UFACTORY = "BSD-3-Clause (licence text in the file; Copyright (c) 2018, UFACTORY Inc.)"

OPEN_LICENCE = (
    'UFACTORY\'s xarm_ros2 names no licence for the package that holds the meshes: xarm_description/package.xml says "TODO: License '
    'declaration". The only licence file of that repository is the BSD-3-Clause text at its root. 25 of the 35 files depend on that '
    "package: 16 unchanged meshes, 7 converted meshes, the generated robot model and its calibration.",
    "The generated robot model holds one length, 3 mm, that was measured on a UFACTORY G2 STEP file for which no licence was found.")
UFACTORY_OPEN = ('OPEN POINT: package.xml of the package that holds the meshes says "TODO: License declaration"; the licence file at the root of '
                 "the xarm_ros2 repository is a BSD-3-Clause text, Copyright (c) 2018, UFACTORY Inc. See open_points")

GROUPS = (          # the globs only name the source of a listed file; the list alone decides what is packed
    {"group": "menagerie", "globs": ("third_party_cad/robot/src/menagerie/ufactory_xarm7/*",),
     "licence": UFACTORY, "licence_files": ((MEN_LIC, SHA_MEN_LIC),),
     "source": "https://github.com/google-deepmind/mujoco_menagerie (ufactory_xarm7/) at "
               "370c43965323c0944b433b202aac5058b5f907a9, unchanged"},
    {"group": "xarm_ros2", "globs": ("third_party_cad/robot/src/xarm_ros2/*",),
     "licence": UFACTORY_OPEN, "licence_files": ((XR2_LIC, SHA_XR2_LIC),),
     "source": "https://github.com/xArm-Developer/xarm_ros2 (branch humble, xarm_description/) at "
               "ac736c92b02de7ca7e0be6f737d77d46707464d8, unchanged"},
    {"group": "g2_meshes", "globs": ("third_party_cad/robot/g2_meshes/*",),
     "licence": "Modified by Rubiknetic. " + UFACTORY_OPEN, "licence_files": (("third_party_cad/robot/g2_meshes/LICENSE",
                                                                SHA_XR2_LIC),),
     "source": "experiments/P2_robot_model/convert_g2_meshes.py (trimesh 5.2.1, pycollada 0.9.3) from xarm_ros2 "
               "xarm_description/meshes/gripper/xarm/*_g2.dae"},
    {"group": "generated", "globs": ("third_party_cad/robot/generated/*",),
     "licence": "Modified by Rubiknetic. " + UFACTORY_OPEN, "licence_files": (("third_party_cad/robot/generated/LICENSE",
                                                                SHA_MEN_LIC), (XR2_LIC, SHA_XR2_LIC)),
     "source": "experiments/P2_robot_model/build_model.py (MuJoCo) from Menagerie xarm7.xml, xarm_ros2 "
               "xarm_description and g2_meshes/"},
    {"group": "tables", "globs": ("experiments/*/results/tables/*.npz", "experiments/*/tables/*.npz"),
     "licence": "Apache-2.0 (project-generated; repository LICENSE and NOTICE)",
     "licence_files": (("LICENSE", None), ("NOTICE", None)),
     "source": "src/rubiknetic/cube_physics/magnets.py near_field_tables(), via "
               "experiments/D8_alignment/d8_1b_checks.py --tables-only"},
)
REPO_FILES = ("LICENSE", "NOTICE")          # read from git at --tracked-rev, packed as REPOSITORY_<name>


class Refused(Exception):
    """Exit 1."""


def place_holder(name: str) -> bool:
    """Signs, blanks and letter case make no difference."""
    words = re.findall(r"[a-z]+", name.lower())
    return "<" in name or ">" in name or "login" in words or " ".join(words) in PLACE_HOLDERS


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_bytes(repo: Path, *args: str) -> bytes:
    """Git's answer about ``repo``. No GIT_* variable of the shell is passed on: GIT_DIR would send the question elsewhere.
    Replacements (refs/replace) are switched off: they hold in this copy only, everybody else gets the original."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    cmd = ["git", "--no-optional-locks", "--no-replace-objects", "-c", "safe.directory=*", "-C", str(repo), *args]
    return subprocess.run(cmd, capture_output=True, check=True, env=env).stdout


def check_repository(args) -> None:
    """--repo is the top folder of a git repository; an archive is written only from the repository this tool stands in."""
    own = LIST_FILE.resolve().parents[1]
    if args.write and args.repo != own:
        raise Refused("--write works only on the repository that this tool stands in; leave --repo out")
    try:
        top = Path(git(args.repo, "rev-parse", "--show-toplevel").strip()).resolve()
    except (subprocess.CalledProcessError, OSError):
        raise Refused("git cannot read the repository") from None
    if top != args.repo:
        raise Refused("the folder given as repository is not the top folder that git reports")


def system_login() -> str:
    """The login as the operating system knows it. Variables of the shell play no part."""
    try:
        import pwd
    except ImportError:                         # Windows
        return os.getlogin()
    return pwd.getpwuid(os.getuid()).pw_name


def git(repo: Path, *args: str) -> str:
    return git_bytes(repo, *args).decode("utf-8")


def load_file_list() -> dict:
    """{path: entry} of the committed list. Every path is one plain relative file name; wildcards are refused."""
    out: dict = {}
    for f in json.loads(LIST_FILE.read_text(encoding="utf-8"))["files"]:
        rel = f["path"]
        if any(c in rel for c in "*?[]\\") or rel.startswith("/") or ".." in rel.split("/") or rel in out:
            raise Refused(f"bad or repeated entry in the file list: {rel}")
        out[rel] = f
    return out


def load_manifests(args) -> tuple[dict, str, str, list]:
    """The main run manifest, its name, its SHA-256, and [(name, artifacts)] of the manifests it is compared with."""
    if args.manifest:                       # only the file name is kept: no local path may reach the archive
        raw = Path(args.manifest).read_bytes()
        return json.loads(raw.decode("utf-8")), Path(args.manifest).name, sha256_bytes(raw), []
    raw = git_bytes(args.repo, "show", f"{args.manifest_rev}:{MANIFEST_REL}")
    cross = [(rel, json.loads(git_bytes(args.repo, "show", f"{args.manifest_rev}:{rel}")).get("artifacts") or {})
             for rel in CROSS_MANIFESTS]
    return json.loads(raw.decode("utf-8")), MANIFEST_REL, sha256_bytes(raw), cross


def classify(rel: str) -> dict:
    if any(fnmatch.fnmatchcase(rel, g) for g in DENY_GLOBS):
        return {"rule": "DENY"}
    for g in GROUPS:
        if any(fnmatch.fnmatchcase(rel, pat) for pat in g["globs"]):
            return {"rule": "ALLOW", **g}
    return {"rule": "UNCLASSIFIED"}


def inside_git_tree(p: Path) -> Path | None:
    for d in (p, *p.parents):
        if (d / ".git").exists():
            return d
    return None


def _encodings(text: str) -> list[tuple[bytes, bytes, bytes]]:
    """[(pattern, 'no letter before', 'no letter after')] for ``text`` in UTF-8, Latin-1 and UTF-16, for data in small letters
    (bytes.lower()): every letter case, blanks . _ - + between the words or nothing, and also without accents."""
    text = unicodedata.normalize("NFC", text)
    plain = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    out = []
    for t in dict.fromkeys((text, plain, unicodedata.normalize("NFD", text))):
        words = [w for w in re.split(r"[\s._+-]+", t) if w]
        for enc in ("utf-8", "latin-1", "utf-16-le", "utf-16-be"):
            def one(c: str, enc=enc) -> bytes:
                forms = sorted({v.encode(enc).lower() for v in (c, c.lower(), c.upper())})
                return re.escape(forms[0]) if len(forms) == 1 else b"(?:" + b"|".join(map(re.escape, forms)) + b")"
            try:
                sep = b"(?:" + b"|".join(re.escape(c.encode(enc)) for c in " \t._+-") + b")*"
                pat = sep.join(b"".join(map(one, w)) for w in words)
            except UnicodeEncodeError:          # this encoding cannot hold the name
                continue
            edge = (b"(?<![a-z])", b"(?![a-z])") if enc in ("utf-8", "latin-1") else (b"", b"")
            out.append((pat, *edge))
    return out


class Names:
    """The private names to look for. The names themselves are never printed or stored, only what kind they are.
    patterns: [(kind, compiled pattern)]; searched, unread, short: kinds that are searched for, that could not be found out,
    and that hold a name too short or too common to be searched for."""

    def __init__(self, args):
        self.patterns: list = []
        self.searched: list[str] = []
        self.unread: list[str] = []
        self.short: list[str] = []
        self._seen: set = set()
        for n in args.refuse_name:
            low = n.strip().lower()
            if place_holder(n):
                raise Refused("--refuse-name: this is a place holder of the manual, not a name. Put the real name in its place")
            if len(low) < 4 or low in GENERIC_NAMES:
                raise Refused("--refuse-name: that name is too short or too common to be searched for")
            self._add("a name given with --refuse-name", [n], parts=True)
        # the login: what the system says is certain; what the shell says is searched for as well
        try:
            certain = system_login()
        except Exception:  # noqa: BLE001
            certain = ""
        self._add("the login name", [certain], strict=True)
        try:
            shell = [getpass.getuser()]
        except Exception:  # noqa: BLE001
            shell = []
        shell += [os.environ.get(v, "") for v in ("LOGNAME", "USER", "LNAME", "USERNAME", "SUDO_USER")]
        self._add("the login name", shell, strict=True, needed=False)
        try:
            host = socket.gethostname()                     # with a domain: the first part by itself too
            self._add("the computer name", [host, host.split(".")[0]], strict=True)
        except Exception:  # noqa: BLE001
            self._add("the computer name", [])

        def ask(*cmd) -> list[str]:
            try:
                return git(args.repo, *cmd).splitlines()
            except (subprocess.CalledProcessError, OSError):
                return []

        def local(mails: list[str]) -> list[str]:
            return mails + [m.split("@")[0].split("+")[-1] for m in mails if m.strip()]
        # who builds: only git's own settings count. The names in old commits are searched for in addition, never instead
        self._add("the git name", [n for n in ask("config", "user.name") if not place_holder(n)], parts=True, strict=True)
        mails = [m for m in ask("config", "user.email") if not place_holder(m.split("@")[0])]         # you@example.com of git's help
        self._add("the git e-mail address", local(mails), parts=True)
        authors = [n for n in ask("log", "-50", "--format=%an%n%cn") if n != "GitHub"]      # GitHub itself, for web commits
        self._add("the name of a commit author", authors, parts=True, strict=True, needed=False)
        self._add("the e-mail address of a commit author", local(ask("log", "-50", "--format=%ae%n%ce")), parts=True, needed=False)

    def _add(self, kind: str, names: list, parts: bool = False, strict: bool = False, needed: bool = True) -> None:
        """``parts``: first and family name one by one too. ``strict``: a name that cannot be searched for is reported.
        ``needed``: no name at all is reported."""
        names = [n.strip() for n in names if n and n.strip()]
        if not names:
            if needed:
                self.unread.append(kind)
            return
        for name in names:
            pieces = [w for w in re.split(r"[\s._+-]+", name.split("@")[0]) if w] if parts else []
            for i, n in enumerate([name, *(pieces if len(pieces) > 1 else [])]):
                if len(n) < 4 or n.lower() in GENERIC_NAMES:
                    if strict and kind not in self.short:
                        self.short.append(kind)
                    continue
                if kind not in self.searched:
                    self.searched.append(kind)
                if (n.lower(), bool(i)) in self._seen:
                    continue
                self._seen.add((n.lower(), bool(i)))
                label = f"a part of {kind}" if i else kind
                for pat, before, after in _encodings(n):         # a part must not stand inside a longer word
                    self.patterns.append((label, re.compile(before + pat + after if i else pat)))

    def gaps(self) -> list[str]:
        """What an archive must not be written with, in plain words."""
        out = [f"{k} could not be found out, so it was not searched for" for k in self.unread]
        return out + [f"{k} is or contains a name too short or too common to be searched for" for k in self.short]


def zip_views(data: bytes) -> list[bytes] | str:
    """Names, notes and contents of a zip file (.npz), or what is wrong with it."""
    out = []
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            infos, end = sorted(z.infolist(), key=lambda i: i.header_offset), 0
            if sum(i.file_size for i in infos) > UNZIP_MAX:
                return "a zip file too large to be searched"
            for i in infos:
                flags, _, clock, day = struct.unpack("<4H", data[i.header_offset + 6:i.header_offset + 14])
                if i.header_offset != end or flags & 8:     # a gap, or sizes that stand elsewhere (numpy writes neither)
                    return "content inside a zip file that its index does not name"
                n, m = struct.unpack("<HH", data[i.header_offset + 26:i.header_offset + 30])
                end = i.header_offset + 30 + n + m + i.compress_size
                local = data[i.header_offset + 30 + n:i.header_offset + 30 + n + m]
                if i.date_time != (1980, 1, 1, 0, 0, 0) or (clock, day) != (0, 0x21):
                    return "a file time inside a zip file"
                for extra in (i.extra, local):  # only the field for large files (id 1) is neutral
                    while extra:
                        kind, size = struct.unpack("<HH", extra[:4])
                        if kind != 1:
                            return "additional data (owner numbers, times) inside a zip file"
                        extra = extra[4 + size:]
                body = z.read(i)
                if body.startswith(PACKED):
                    return "packed content inside a zip file, which is not searched"
                out += [i.filename.encode("utf-8", "replace"), i.comment, body]
            if end != z.start_dir:
                return "content inside a zip file that its index does not name"
            out.append(z.comment)
    except (zipfile.BadZipFile, zlib.error, struct.error, NotImplementedError, RuntimeError, EOFError, OSError):
        return "a zip file that cannot be searched"
    return out


def leak(data: bytes, names: list | tuple = ()) -> str | None:
    """A local path or a private name in ``data``: as text in UTF-8, Latin-1 or UTF-16, or in a member of a zip file (.npz).
    In every kind of file, meshes included. Says what kind of thing was found, never the thing itself."""
    views = [data]
    if b"\0" in data:
        views.append(data.replace(b"\0", b""))              # UTF-16 text becomes plain text
    if data.startswith(ZIP):
        inside = zip_views(data)
        if isinstance(inside, str):
            return inside
        views += inside
    elif data.startswith(PACKED):
        return "packed content, which is not searched"
    for v in views:
        if LOCAL_PATH.search(v):
            return "a local path"
    for v in map(bytes.lower, views):
        for what, pat in names:
            if pat.search(v):
                return what
    return None


def read_checked(p: Path, size: int | None, want: str, names: list | tuple = ()) -> tuple[bytes | None, str]:
    """(content, "OK"), or (None, what is wrong)."""
    if p.is_symlink() or not p.is_file():
        return None, "NOT_A_REGULAR_FILE" if p.is_symlink() or p.exists() else "MISSING"
    if size is not None and p.stat().st_size != size:
        return None, "SHA_MISMATCH"                       # another size is another content; the file is not read
    data = p.read_bytes()
    got = sha256_bytes(data)
    if got in DENY_SHA256:
        return None, f"DENY ({DENY_SHA256[got]})"
    if got != want:
        return None, "SHA_MISMATCH"
    why = leak(data, names)
    return (None, f"CONTAINS {why}") if why else (data, "OK")


def plan(args) -> tuple[dict, dict]:
    """The dry-run report, and {path in the archive: (bytes, group)} of everything that passed."""
    listed = load_file_list()
    man, man_name, man_sha, cross = load_manifests(args)
    arts = man.get("artifacts") or {}
    tracked = set(git(args.repo, "ls-tree", "-r", "--name-only", args.tracked_rev).splitlines())
    src_root, who = Path(args.source_root).resolve(), Names(args)
    names = who.patterns
    rows, problems, licence_rows, data = [], [], {}, {}
    problems += [f"TRACKED in git, must never be committed: {r}" for r in listed if r in tracked]
    problems += [f"NOT_IN_MANIFEST: {r}" for r in listed if r not in arts]
    for name, other in cross:
        problems += [f"SHA_MISMATCH between the list and {name}: {r}" for r in listed
                     if other.get(r) != listed[r]["sha256"]]
    for rel, want in sorted(arts.items()):
        if rel in tracked:
            continue                                  # in every clone already; not bundled
        c = classify(rel)
        row = {"path": rel, "manifest_sha256": want, "rule": c["rule"], "group": c.get("group")}
        rows.append(row)
        if c["rule"] != "ALLOW":
            problems.append(f"{c['rule']}: {rel}")
            continue
        e = listed.get(rel)
        if e is None:
            row["rule"] = "NOT_ON_LIST"
            problems.append(f"NOT_ON_LIST: {rel}")
            continue
        if e["group"] != c["group"]:
            problems.append(f"GROUP differs from the list ({e['group']}, {c['group']}): {rel}")
        if e["sha256"] != want:
            row["status"] = "SHA_MISMATCH"
            problems.append(f"SHA_MISMATCH: {rel} (the list and the run manifest differ)")
            continue
        b, status = read_checked(src_root / rel, e.get("size"), want, names)
        row.update(status=status, licence=c["licence"], source=c["source"], kind=e.get("kind"))
        if b is None:
            problems.append(f"{status}: {rel}")
        else:
            row.update(size=len(b), sha256=want)
            data[rel] = (b, c["group"])
        for lic, lic_sha in c["licence_files"]:
            if lic in licence_rows:
                continue
            if lic in REPO_FILES:
                lb, st = git_bytes(args.repo, "show", f"{args.tracked_rev}:{lic}"), "OK"
                if leak(lb, names):
                    lb, st = None, f"CONTAINS {leak(lb, names)}"
            else:
                lb, st = read_checked(src_root / lic, None, lic_sha, names)
            lrow = {"path": lic, "expected_sha256": lic_sha, "for_group": c["group"], "status": st}
            if lb is None:
                problems.append(f"BLOCKED licence file {st}: {lic}")
            else:
                lrow.update(size=len(lb), sha256=sha256_bytes(lb))
                data[("REPOSITORY_" + lic) if lic in REPO_FILES else lic] = (lb, "licence")
            licence_rows[lic] = lrow
    ok = [r for r in rows if r.get("status") == "OK"]
    return {"tool": "tools/build_artifact_bundle.py", "manifest": man_name, "manifest_sha256": man_sha,
            "manifest_commit": man.get("commit"), "compared_with": [n for n, _ in cross],
            "tracked_rev_sha": git(args.repo, "rev-parse", f"{args.tracked_rev}^{{commit}}").strip(),
            "n_listed": len(listed), "n_manifest_artifacts": len(arts), "n_untracked": len(rows), "n_ok": len(ok),
            "bytes_ok": sum(r["size"] for r in ok), "names_searched": who.searched, "names_gaps": who.gaps(), "files": rows,
            "licence_files": list(licence_rows.values()),
            "problems": problems}, data


NOTICE_TEXT = """Rubiknetic {version}: robot model and magnet table (35 files that the public repository does not contain)

Install them into a clone with tools/install_artifact_bundle.py of the same release. They are optional: the committed
results can be checked without them. BUNDLE_MANIFEST.json lists every file with its SHA-256.

1. UNCHANGED FILES (25)
- third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/ (9 files), from MuJoCo Menagerie,
  https://github.com/google-deepmind/mujoco_menagerie, folder ufactory_xarm7,
  commit 370c43965323c0944b433b202aac5058b5f907a9.
  Licence file of that folder: BSD-3-Clause text, Copyright (c) 2018, UFACTORY Inc. A copy is in
  third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE.
- third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/ (16 files), from UFACTORY xarm_ros2,
  https://github.com/xArm-Developer/xarm_ros2, commit ac736c92b02de7ca7e0be6f737d77d46707464d8.
  Licence file at the root of that repository: BSD-3-Clause text, Copyright (c) 2018, UFACTORY Inc. A copy is in
  third_party_cad/robot/src/xarm_ros2/LICENSE.

2. MODIFIED FILES (9), made by Rubiknetic from files of the two sources above
- third_party_cad/robot/g2_meshes/ (7 files), from xarm_ros2 xarm_description/meshes/gripper/xarm/<name>_g2.dae with
  experiments/P2_robot_model/convert_g2_meshes.py:
  base_link_g2.stl: converted from .dae to binary .stl; 159 stray fragments (300 faces) far from the part removed.
  left_finger_g2.stl, left_inner_knuckle_g2.stl, left_outer_knuckle_g2.stl, right_finger_g2.stl,
  right_inner_knuckle_g2.stl, right_outer_knuckle_g2.stl: each converted from .dae to binary .stl; nothing removed.
- third_party_cad/robot/generated/xarm7_g2_1305+.xml, from Menagerie xarm7.xml with
  experiments/P2_robot_model/build_model.py. Changed: model name and mesh paths; arm meshes replaced by the xarm_ros2
  1305 meshes; gripper meshes replaced by the 7 files above; arm force limits set to the values of xarm_ros2
  joint_limits_1305.yaml; gravity compensation switched on; mounting angle of the gripper; friction loss of the gripper
  joints set to 0; strength, damping, force limit and range of the gripper drive; gripper opening limited to 85 mm; outer
  finger pads 3 mm longer; two measuring points added; start position of the gripper.
- third_party_cad/robot/generated/xarm7_g2_1305+_gripper_calibration.json: 16 numbers computed from that model by the
  same script.
Copies of the UFACTORY licence text are in both folders (LICENSE).

3. OWN FILE (1)
- experiments/D8_alignment/results/tables/ (1 file): computed by Rubiknetic code. Licence: Apache License 2.0
  (REPOSITORY_LICENSE, REPOSITORY_NOTICE).

4. WHAT THE SOURCES SAY, AND DO NOT SAY
- In xarm_ros2, the package that holds the meshes (xarm_description) has this entry in its package.xml:
  "<license>TODO: License declaration</license>". The only licence file in that repository is the one at its root. This
  concerns the 16 unchanged xarm_ros2 files, the 7 converted meshes, and the generated model, which uses values from
  that package, with its calibration file.
- Values in the generated model that come from other UFACTORY documents, among them: 3 mm for the finger pads, measured
  on the G2 STEP file offered at https://www.ufactory.cc/download/ (no licence text was found there; the page footer
  reads "All Rights Reserved"); 85 mm opening and 10 to 50 N grip force, from the G2 user manual.
- No UFACTORY STEP file, no shape taken from one, and no GrabCAD material is included.
Sources read on 2026-12-23. Neither UFACTORY nor Google DeepMind endorses this project.
"""


def archive_bytes(pl: dict, data: dict, version: str, mtime: int, names: list | tuple = ()) -> bytes:
    """The whole .tar.gz, made in memory (the input is about 9 MB)."""
    members = {rel: b for rel, (b, _) in data.items()}
    groups = {rel: g for rel, (_, g) in data.items()}
    members[BUNDLE_NOTICE], groups[BUNDLE_NOTICE] = NOTICE_TEXT.format(version=version).encode("utf-8"), "notice"
    doc = {k: pl[k] for k in ("tool", "manifest", "manifest_sha256", "manifest_commit", "tracked_rev_sha")}
    doc["version"], doc["open_points"] = version, list(OPEN_LICENCE)
    doc["groups"] = {g["group"]: {"licence": g["licence"], "source": g["source"]} for g in GROUPS}
    doc["files"] = [{"path": r, "size": len(members[r]), "sha256": sha256_bytes(members[r]), "group": groups[r]}
                    for r in sorted(members)]
    members[BUNDLE_MANIFEST] = (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode("utf-8")
    for rel in (BUNDLE_NOTICE, BUNDLE_MANIFEST):
        if leak(members[rel], names):
            raise Refused(f"{rel} would contain {leak(members[rel], names)}")
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as t:
        for rel in sorted(members):
            ti = tarfile.TarInfo(f"rubiknetic-artifacts-{version}/{rel}")
            ti.size, ti.mtime, ti.mode, ti.uid, ti.gid = len(members[rel]), mtime, 0o644, 0, 0
            t.addfile(ti, io.BytesIO(members[rel]))
    gz = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", compresslevel=9, fileobj=gz, mtime=0) as f:
        f.write(raw.getvalue())
    return gz.getvalue()


def page_problem(args) -> str | None:
    """What is wrong with the reader's page at the release commit. It must say itself that it is ready: exactly one line RELEASED, with
    the version of the package. In addition no sentence of the old note may be left; for that search letter case, line breaks and
    markup make no difference."""
    try:
        text = git(args.repo, "show", f"{args.tracked_rev}:{READER_PAGE}")
    except subprocess.CalledProcessError:
        return f"{READER_PAGE} does not exist at the release commit"
    versions, seen = text, re.sub(r"<!--.*?(?:-->|\Z)|^```.*?(?:^```|\Z)", "", text, flags=re.S | re.M)     # a comment or an example does not count
    text = " ".join(re.sub(r"<[^>\n]*>|[*_`~>#|\\]", " ", html.unescape(text)).lower().split())
    if any(s in text for s in NOTE_SENTENCES):
        return f'{READER_PAGE} still holds the note "{NOT_YET}" or a part of it. Remove all of the note in the commit that gets the tag'
    said = re.findall("^" + re.escape(RELEASED).replace(r"\{\}", "(.*)") + r"[ \t]*\r?$", seen, re.M)
    want = args.version or (said[0] if said and VERSION_RE.fullmatch(said[0]) else "v0.1.0")
    if said != [want]:
        return f"{READER_PAGE} does not say that it is ready. It needs exactly one line of its own: {RELEASED.format(want)}"
    if set(re.findall(r"v\d+\.\d+\.\d+", versions)) != {want.split("-")[0]}:
        return f"{READER_PAGE} names another version than {want}"
    return None


def commit_problem(args) -> str | None:
    """The package is made from the commit that is checked out, and that commit is on the public main branch."""
    try:
        rel, head = (git(args.repo, "rev-parse", "--verify", f"{r}^{{commit}}") for r in (args.tracked_rev, "HEAD"))
        if rel != head:
            return "--tracked-rev is not the commit that is checked out. Check out the commit that gets the tag"
    except subprocess.CalledProcessError:
        return "git does not know the release commit"
    try:
        git(args.repo, "merge-base", "--is-ancestor", rel.strip(), REMOTE_MAIN)
    except subprocess.CalledProcessError:
        return "the release commit is not on origin/main, as far as this copy knows. Push it to main first, then run git fetch origin"
    return None


def write_gate(args) -> list[str]:
    """Everything that is still missing before an archive may be written; each entry says what to do."""
    who, out = Names(args), []
    if not args.refuse_name:
        out.append("no --refuse-name given. The tool cannot find out the Windows login or other user names by itself: give each one, "
                   "and your name, with --refuse-name")
    out += [f"{k} could not be found out, so it would not be searched for. Repair that (for example with git config)" for k in who.unread]
    if who.short and not args.short_names_not_searched_accepted:
        out.append(f"too short or too common to be searched for: {', '.join(who.short)} (or one of its parts). Look through the files for it "
                   "yourself, then add --short-names-not-searched-accepted")
    if not args.licence_entry_open_accepted:
        out.append("two licence points are open (listed under OPEN LICENCE POINTS). Whether the files are published all the same is the decision of the project owner. If, and "
                   "only if, the owner has decided so, add --licence-entry-open-accepted. This tool knows of no such decision")
    return out + [p for p in (commit_problem(args), page_problem(args)) if p]


def write_archive(pl: dict, data: dict, args) -> tuple[Path, str]:
    if git_bytes(args.repo, "show", f"{args.tracked_rev}:{LIST_REL}") != LIST_FILE.read_bytes():
        raise Refused(f"{LIST_REL} differs from the one at {args.tracked_rev}: use the tool of the release commit")
    mtime = int(git(args.repo, "log", "-1", "--format=%ct", args.tracked_rev))
    out = Path(args.out).resolve() / f"rubiknetic-artifacts-{args.version}.tar.gz"
    blob = archive_bytes(pl, data, args.version, mtime, Names(args).patterns)
    digest = sha256_bytes(blob)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("xb") as f:                             # never overwrites
        f.write(blob)
    with Path(f"{out}.sha256").open("xb") as f:
        f.write(f"{digest}  {out.name}\n".encode())
    if sha256_bytes(out.read_bytes()) != digest:
        raise RuntimeError(f"{out} reads back differently")
    return out, digest


def print_open_points() -> None:
    print("OPEN LICENCE POINTS (the project owner decides; this tool does not):")
    for p in OPEN_LICENCE:
        print(f"  - {p}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], allow_abbrev=False)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--manifest-rev", default="main")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--tracked-rev", default="HEAD")
    ap.add_argument("--source-root", type=Path)
    ap.add_argument("--refuse-name", action="append", default=[], metavar="NAME",
                    help="a private name that must not be in any file (repeatable; never printed or stored)")
    ap.add_argument("--short-names-not-searched-accepted", action="store_true",
                    help="write although a name of yours is too short to be searched for (you have looked yourself)")
    ap.add_argument("--licence-entry-open-accepted", action="store_true",
                    help="write although the licence points are open; only after the project owner has decided to publish")
    ap.add_argument("--list", action="store_true", help="print every file with its size and SHA-256")
    ap.add_argument("--json", type=Path, help="write the plan as JSON (outside any git working tree)")
    ap.add_argument("--write", action="store_true", help="make the archive (needs --out and --version)")
    ap.add_argument("--out", type=Path, help="folder for the archive, outside any git working tree")
    ap.add_argument("--version", help="release version, for example v0.1.0")
    a = ap.parse_args(argv)
    a.repo = a.repo.resolve()
    a.source_root = (a.source_root or a.repo).resolve()
    try:
        if a.write and not a.out:
            raise Refused("--write needs --out")
        for p in (a.out, a.json):
            if p is not None and inside_git_tree(Path(p).resolve()):
                raise Refused(f"refusing {p}: inside a git working tree (packages stay outside every repository)")
        if a.write:
            if not a.version or not VERSION_RE.fullmatch(a.version):
                raise Refused("--write needs --version like v0.1.0")
            for end in (".tar.gz", ".tar.gz.sha256"):
                if (a.out / f"rubiknetic-artifacts-{a.version}{end}").exists():
                    raise Refused(f"refusing to write rubiknetic-artifacts-{a.version}{end}: it exists already")
            if a.manifest:
                raise Refused("--manifest is for dry runs only: an archive is compared with the committed manifests")
            check_repository(a)
            missing = write_gate(a)
            if missing:
                print_open_points()
                raise Refused("no archive is written:\n" + "\n".join(f"  - {m}" for m in missing))
        try:
            check_repository(a)
            pl, data = plan(a)
        except subprocess.CalledProcessError as e:
            print(f"git failed: {e.cmd}: {(e.stderr or b'').decode('utf-8', 'replace')}", file=sys.stderr)
            return 2
        print(f"manifest: {pl['manifest']} (sha256 {pl['manifest_sha256'][:16]}..., run commit "
              f"{pl['manifest_commit']}); compared with {len(pl['compared_with'])} more")
        print(f"tracked at {pl['tracked_rev_sha'][:12]}: "
              f"{pl['n_manifest_artifacts'] - pl['n_untracked']} of {pl['n_manifest_artifacts']} artifacts "
              f"(not bundled); untracked: {pl['n_untracked']}; on the list: {pl['n_listed']}; OK: {pl['n_ok']} "
              f"({pl['bytes_ok']:,} bytes)")
        print("searched every file for local paths and for: " + (", ".join(pl["names_searched"]) or "no name at all"))
        print("(kinds only, the names are not shown; first and family name also one by one, if they have four letters or more)")
        if not a.refuse_name:
            print("NOT SEARCHED FOR: the Windows login and other user names. The tool cannot find them out; give them with --refuse-name")
        elif sys.platform != "win32":
            print("NOT KNOWN: whether the Windows login is among the names you gave. This tool cannot find it out here. If it is missing, or if "
                  "other people used this computer, give each name with --refuse-name")
        for g in pl["names_gaps"]:
            print(f"NOT SEARCHED FOR: {g}")
        for p in (commit_problem(a), page_problem(a)):
            if p:
                print(f"NOT READY for --write: {p}")
        print_open_points()
        by_group: dict = {}
        for r in pl["files"]:
            by_group.setdefault((r["rule"], r.get("group")), []).append(r)
        for (rule, group), rs in sorted(by_group.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
            print(f"  {rule:12s} {str(group):10s} {len(rs):3d} files, {sum(r.get('size', 0) for r in rs):>10,} "
                  f"bytes, status {sorted({r.get('status', '-') for r in rs})}")
        for lr in pl["licence_files"]:
            print(f"  licence      {lr['path']} ({lr.get('size')} bytes) {lr['status']}")
        if a.list:
            for r in pl["files"]:
                print(f"    {r.get('status', r['rule']):12s} {str(r.get('kind')):9s}{r.get('size', 0):>9,} "
                      f"{r.get('sha256', '-')} {r['path']}")
        if a.json:
            a.json.write_text(json.dumps(pl, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            print(f"plan written: {a.json}")
        if pl["problems"]:
            print(f"REFUSED: {len(pl['problems'])} problem(s):")
            for p in pl["problems"]:
                print(f"  - {p}")
            if any("CONTAINS a" in p or "CONTAINS the" in p for p in pl["problems"]):
                print("CONTAINS: look into the file. If the find is an ordinary word and no name, the file is still refused: there is no "
                      "switch for that, change this tool with a second person looking on.")
            return 2
        if not a.write:
            print(f"DRY RUN: nothing copied. The archive would hold {pl['n_ok']} artifacts, "
                  f"{len(pl['licence_files'])} licence files, {BUNDLE_NOTICE} and {BUNDLE_MANIFEST}.")
            return 0
        out, digest = write_archive(pl, data, a)
        print(f"archive written: {out} ({out.stat().st_size:,} bytes)\nsha256: {digest}")
        return 0
    except (Refused, FileExistsError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
