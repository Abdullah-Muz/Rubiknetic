#!/usr/bin/env python3
"""Release package with the 35 files a public clone lacks (robot model and one magnet table; P-213 (2)).

A public clone has no robot model and no near-field magnet table: both are git-ignored. This tool packs exactly the 35
files named one by one in tools/artifact_bundle_files.json into a reproducible .tar.gz for a GitHub release. It never
uploads anything, has no network code, writes nothing into a repository and never changes its inputs. The reader's
side is tools/install_artifact_bundle.py. Instructions: docs/release/PACKAGE_HOWTO.md.

What it refuses (exit 2; nothing is written):
  - a file that is not on the list (there are no wildcards), or a listed file that the run manifest does not name;
  - a listed file that is tracked in git (these files are never committed);
  - DENY: UFACTORY STEP files and everything derived from them, the GrabCAD cube and its derivatives, and secrets, by
    path (DENY_GLOBS) and by content (DENY_SHA256, so a renamed copy is refused too);
  - a file whose size or SHA-256 differs from the list, from the scored G2 run manifest (the default --manifest), or
    from the G4 pilot manifests in CROSS_MANIFESTS;
  - a missing or different licence file of a source group;
  - a file that contains a local path or the name of the user who builds.
Default: a dry run that lists the files. Only --write makes an archive, in a folder outside every git working tree:
  <out>/rubiknetic-artifacts-<version>.tar.gz and <the same>.sha256
The archive holds the 35 files, the licence texts, BUNDLE_NOTICE.txt and BUNDLE_MANIFEST.json (sizes, SHA-256). Entries
are sorted, with the commit time of --tracked-rev, uid and gid 0, no user names, and a gzip header without name or time.
The same commit, version and Python/zlib give the same bytes.

Usage (WSL project venv or any Python 3.10+ with git; standard library only):
  python -B tools/build_artifact_bundle.py --source-root <main tree> [--list]
  python -B tools/build_artifact_bundle.py --source-root <main tree> --manifest-rev v0.1.0 --tracked-rev v0.1.0 \\
      --write --version v0.1.0 --out <folder outside git>
Options:
  --manifest PATH      a run MANIFEST.json instead of the scored one (a file; no comparison with the others)
  --manifest-rev REV   git revision the manifests are read from (default main)
  --repo PATH          the repository whose git decides "tracked" (default: this file's repository)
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
import io  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
from pathlib import Path  # noqa: E402

DEFAULT_REPO = Path(__file__).resolve().parents[1]
LIST_REL = "tools/artifact_bundle_files.json"
LIST_FILE = DEFAULT_REPO / LIST_REL
MANIFEST_REL = "experiments/E8_scored_g2/results/MANIFEST.json"                    # the scored G2 run (128/128, P-144)
CROSS_MANIFESTS = ("experiments/E9_scored_g4/pilot_d10/run/results/MANIFEST.json",
                   "experiments/E9_scored_g4/pilot_r2/run/results/MANIFEST.json")  # unscored pilots, same inputs
BUNDLE_MANIFEST = "BUNDLE_MANIFEST.json"
BUNDLE_NOTICE = "BUNDLE_NOTICE.txt"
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
LOCAL_PATH = re.compile(rb"/home/[A-Za-z0-9]|/mnt/[a-z]/|/Users/[A-Za-z0-9]|[A-Za-z]:\\{1,2}(?:Users|dev)\\")

MEN_LIC = "third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE"
XR2_LIC = "third_party_cad/robot/src/xarm_ros2/LICENSE"
SHA_MEN_LIC = "4fe659325706d0fc41592c8743d085a0bdf778056249f2a108943d22be916fb2"   # 1,522 bytes
SHA_XR2_LIC = "685e81e0cd30124e24e834ea2bf39bfead4efc9907d021bc9d1ae0f2dcea1431"   # 1,538 bytes
UFACTORY = "BSD-3-Clause (licence text in the file; Copyright (c) 2018, UFACTORY Inc.)"

GROUPS = (          # the globs only name the source of a listed file; the list alone decides what is packed
    {"group": "menagerie", "globs": ("third_party_cad/robot/src/menagerie/ufactory_xarm7/*",),
     "licence": UFACTORY, "licence_files": ((MEN_LIC, SHA_MEN_LIC),),
     "source": "https://github.com/google-deepmind/mujoco_menagerie (ufactory_xarm7/) at "
               "370c43965323c0944b433b202aac5058b5f907a9, unchanged"},
    {"group": "xarm_ros2", "globs": ("third_party_cad/robot/src/xarm_ros2/*",),
     "licence": UFACTORY, "licence_files": ((XR2_LIC, SHA_XR2_LIC),),
     "source": "https://github.com/xArm-Developer/xarm_ros2 (branch humble, xarm_description/) at "
               "ac736c92b02de7ca7e0be6f737d77d46707464d8, unchanged"},
    {"group": "g2_meshes", "globs": ("third_party_cad/robot/g2_meshes/*",),
     "licence": UFACTORY + "; derived work", "licence_files": (("third_party_cad/robot/g2_meshes/LICENSE",
                                                                SHA_XR2_LIC),),
     "source": "experiments/P2_robot_model/convert_g2_meshes.py (trimesh 5.2.1, pycollada 0.9.3) from xarm_ros2 "
               "xarm_description/meshes/gripper/xarm/*_g2.dae"},
    {"group": "generated", "globs": ("third_party_cad/robot/generated/*",),
     "licence": UFACTORY + "; derived work", "licence_files": (("third_party_cad/robot/generated/LICENSE",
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


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git_bytes(repo: Path, *args: str) -> bytes:
    cmd = ["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(repo), *args]
    return subprocess.run(cmd, capture_output=True, check=True).stdout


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


def leak(data: bytes) -> str | None:
    """A local path, or (in a text file) the builder's user name."""
    if LOCAL_PATH.search(data):
        return "a local path"
    try:
        user = getpass.getuser().encode()
    except Exception:  # noqa: BLE001  (no user name known: nothing to look for)
        return None
    if len(user) >= 4 and b"\0" not in data and re.search(rb"(?i)\b" + re.escape(user) + rb"\b", data):
        return "the builder's user name"
    return None


def read_checked(p: Path, size: int | None, want: str) -> tuple[bytes | None, str]:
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
    why = leak(data)
    return (None, f"CONTAINS {why}") if why else (data, "OK")


def plan(args) -> tuple[dict, dict]:
    """The dry-run report, and {path in the archive: (bytes, group)} of everything that passed."""
    listed = load_file_list()
    man, man_name, man_sha, cross = load_manifests(args)
    arts = man.get("artifacts") or {}
    tracked = set(git(args.repo, "ls-tree", "-r", "--name-only", args.tracked_rev).splitlines())
    src_root = Path(args.source_root).resolve()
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
        b, status = read_checked(src_root / rel, e.get("size"), want)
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
                if leak(lb):
                    lb, st = None, f"CONTAINS {leak(lb)}"
            else:
                lb, st = read_checked(src_root / lic, None, lic_sha)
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
            "bytes_ok": sum(r["size"] for r in ok), "files": rows, "licence_files": list(licence_rows.values()),
            "problems": problems}, data


NOTICE_TEXT = """Rubiknetic {version}: robot model and magnet table (35 files that the public repository does not contain)

Install them into a clone with tools/install_artifact_bundle.py of the same release. They are optional: the committed
results can be checked without them.

- third_party_cad/robot/src/menagerie/ufactory_xarm7/ (9 files): unchanged files from MuJoCo Menagerie
  (https://github.com/google-deepmind/mujoco_menagerie, ufactory_xarm7/), BSD-3-Clause,
  Copyright (c) 2018, UFACTORY Inc. Licence: third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE.
- third_party_cad/robot/src/xarm_ros2/ (16 files): unchanged files from UFACTORY xarm_ros2
  (https://github.com/xArm-Developer/xarm_ros2, xarm_description/), BSD-3-Clause,
  Copyright (c) 2018, UFACTORY Inc. Licence: third_party_cad/robot/src/xarm_ros2/LICENSE.
- third_party_cad/robot/g2_meshes/ (7 files) and third_party_cad/robot/generated/ (2 files): MODIFIED VERSIONS, made by
  Rubiknetic from the two sources above with experiments/P2_robot_model/convert_g2_meshes.py and build_model.py. The
  same BSD-3-Clause licence applies; a copy is in each folder (LICENSE).
- experiments/D8_alignment/results/tables/ (1 file): computed by Rubiknetic code; Apache License 2.0
  (REPOSITORY_LICENSE, REPOSITORY_NOTICE).

No UFACTORY STEP file, no shape taken from one, and no GrabCAD material is included. Two lengths in the generated robot
model come from UFACTORY documents: the outer finger pads are 3 mm longer than in MuJoCo Menagerie (measured on
UFACTORY's published G2 STEP file), and the gripper opens 85 mm (G2 user manual).
Neither UFACTORY nor Google DeepMind endorses this project. BUNDLE_MANIFEST.json lists every file with its SHA-256.
"""


def archive_bytes(pl: dict, data: dict, version: str, mtime: int) -> bytes:
    """The whole .tar.gz, made in memory (the input is about 9 MB)."""
    members = {rel: b for rel, (b, _) in data.items()}
    groups = {rel: g for rel, (_, g) in data.items()}
    members[BUNDLE_NOTICE], groups[BUNDLE_NOTICE] = NOTICE_TEXT.format(version=version).encode("utf-8"), "notice"
    doc = {k: pl[k] for k in ("tool", "manifest", "manifest_sha256", "manifest_commit", "tracked_rev_sha")}
    doc["version"] = version
    doc["groups"] = {g["group"]: {"licence": g["licence"], "source": g["source"]} for g in GROUPS}
    doc["files"] = [{"path": r, "size": len(members[r]), "sha256": sha256_bytes(members[r]), "group": groups[r]}
                    for r in sorted(members)]
    members[BUNDLE_MANIFEST] = (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode("utf-8")
    for rel in (BUNDLE_NOTICE, BUNDLE_MANIFEST):
        if leak(members[rel]):
            raise Refused(f"{rel} would contain {leak(members[rel])}")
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


def write_archive(pl: dict, data: dict, args) -> tuple[Path, str]:
    if git_bytes(args.repo, "show", f"{args.tracked_rev}:{LIST_REL}") != LIST_FILE.read_bytes():
        raise Refused(f"{LIST_REL} differs from the one at {args.tracked_rev}: use the tool of the release commit")
    mtime = int(git(args.repo, "log", "-1", "--format=%ct", args.tracked_rev))
    out = Path(args.out).resolve() / f"rubiknetic-artifacts-{args.version}.tar.gz"
    blob = archive_bytes(pl, data, args.version, mtime)
    digest = sha256_bytes(blob)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("xb") as f:                             # never overwrites
        f.write(blob)
    with Path(f"{out}.sha256").open("xb") as f:
        f.write(f"{digest}  {out.name}\n".encode())
    if sha256_bytes(out.read_bytes()) != digest:
        raise RuntimeError(f"{out} reads back differently")
    return out, digest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--manifest-rev", default="main")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--tracked-rev", default="HEAD")
    ap.add_argument("--source-root", type=Path)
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
        try:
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
