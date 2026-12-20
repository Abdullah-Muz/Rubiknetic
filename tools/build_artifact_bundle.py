#!/usr/bin/env python3
"""Local artifact bundle for a public clone (G7 groundwork; PROPOSAL, docs/G7_ARTIFACT_DISTRIBUTION_PROPOSAL.md).

A clean public clone reproduces PR2's 7/10 from the records, but `verdict.verdict()` with its default artifact check
reads INVALID because 35 manifest artifacts are git-ignored (experiments/D50_verify_g4/pr2_clean_clone/README.md):
34 robot-model files under third_party_cad/robot/ and one near-field table. This tool selects, from a run manifest's
`artifacts` map, the entries that are NOT tracked in git, classifies each by source, checks its SHA-256 against the
manifest and the source's licence file against a recorded SHA-256, and either lists the result (the default, a dry
run that writes nothing) or, only with --write, copies the allowed files and their licence files into a NEW folder
outside every git working tree, with BUNDLE_MANIFEST.json (sha256 of every bundled file) and BUNDLE_NOTICE.txt.

It never uploads anything, has no network code, never writes into a repository and never modifies its inputs.

Policy (first matching rule wins; applied to every untracked manifest artifact):
  1. DENY   UFACTORY STEP files and everything derived from them, the GrabCAD cube and its derivatives, secrets
            (third_party_cad/robot/g2_step_derived/, */ufactory_g2_step/*, *.step/*.stp, *.glb, *.snapshot.*.zip,
            *Assembled_Rubiks_Cube*, *m3_hulls*, .env, *.pem, *.key). The tool REFUSES (exit 2): such a file can
            never enter a bundle, whatever a manifest lists.
  2. ALLOW  a source group below whose licence file is present and has the recorded SHA-256 (else BLOCKED, exit 2).
  3. REFUSE anything else (UNCLASSIFIED, exit 2): a new source needs a licence check and a new group first.

Groups (licence files as found on disk in the git-ignored folder; provenance from third_party_cad/robot/SOURCES.md):
  menagerie  third_party_cad/robot/src/menagerie/ufactory_xarm7/  BSD-3-Clause text, (c) 2018 UFACTORY Inc.
  xarm_ros2  third_party_cad/robot/src/xarm_ros2/                 BSD-3-Clause text, (c) 2018 UFACTORY Inc.
  g2_meshes  third_party_cad/robot/g2_meshes/  (derived from xarm_ros2 .dae)  carries the xarm_ros2 licence copy
  generated  third_party_cad/robot/generated/  (derived from both)            carries the Menagerie licence copy
  tables     experiments/*/results/tables/*.npz, experiments/*/tables/*.npz  project-generated, Apache-2.0
The bundle keeps repository-relative paths, so it is unpacked at the root of a clone.

Usage (WSL project venv; the default is a dry run):
  python -B tools/build_artifact_bundle.py --source-root /mnt/c/dev/Rubiknetic [--manifest-rev main] [--list]
  python -B tools/build_artifact_bundle.py --source-root DIR --write --out /scratch/rubiknetic_pr2_artifacts
Options:
  --manifest PATH      a run MANIFEST.json (default: read MANIFEST_REL from git at --manifest-rev)
  --manifest-rev REV   git revision to read the manifest from (default main) when --manifest is not given
  --repo PATH          the repository whose git decides "tracked" (default: this file's repository)
  --tracked-rev REV    revision for the tracked-file list (default HEAD)
  --source-root PATH   working folder that holds the git-ignored files (read only; default --repo)
  --json PATH          also write the dry-run plan as JSON (refused inside a git working tree)
Exit codes: 0 ok; 1 refused (bad arguments; output exists, is not empty, or lies inside a git working tree);
2 a DENY, UNCLASSIFIED, BLOCKED, missing or hash-mismatched artifact, or git failed.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import fnmatch  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

DEFAULT_REPO = Path(__file__).resolve().parents[1]
MANIFEST_REL = "experiments/E9_scored_g4/pilot_r2/run/results/MANIFEST.json"
BUNDLE_MANIFEST = "BUNDLE_MANIFEST.json"
BUNDLE_NOTICE = "BUNDLE_NOTICE.txt"

DENY_GLOBS = ("third_party_cad/robot/g2_step_derived/*", "*/ufactory_g2_step/*", "*.step", "*.STEP", "*.stp",
              "*.STP", "*.glb", "*.snapshot.*.zip", "*Assembled_Rubiks_Cube*", "*m3_hulls*", ".env", ".env.*",
              "*/.env", "*.pem", "*.key")

MEN_LIC = "third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE"
XR2_LIC = "third_party_cad/robot/src/xarm_ros2/LICENSE"
SHA_MEN_LIC = "4fe659325706d0fc41592c8743d085a0bdf778056249f2a108943d22be916fb2"   # 1,522 bytes
SHA_XR2_LIC = "685e81e0cd30124e24e834ea2bf39bfead4efc9907d021bc9d1ae0f2dcea1431"   # 1,538 bytes
UFACTORY = "BSD-3-Clause (licence text in the file; Copyright (c) 2018, UFACTORY Inc.)"

GROUPS = (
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


class Refused(Exception):
    """Exit 1."""


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(repo: Path, *args: str) -> str:
    cmd = ["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(repo), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=True, encoding="utf-8").stdout


def load_manifest(args) -> tuple[dict, str, str]:
    if args.manifest:
        raw = Path(args.manifest).read_bytes()
        src = str(Path(args.manifest).resolve())
    else:
        cmd = ["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(args.repo), "show",
               f"{args.manifest_rev}:{MANIFEST_REL}"]
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
        src = f"git {args.manifest_rev}:{MANIFEST_REL}"
    return json.loads(raw.decode("utf-8")), src, hashlib.sha256(raw).hexdigest()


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


def plan(args) -> dict:
    man, man_src, man_sha = load_manifest(args)
    arts = man.get("artifacts") or {}
    tracked = set(git(args.repo, "ls-tree", "-r", "--name-only", args.tracked_rev).splitlines())
    src_root = Path(args.source_root).resolve()
    rows, problems, licence_rows = [], [], {}
    for rel, want in sorted(arts.items()):
        if rel in tracked:
            continue                                  # in every clone already; not bundled
        c = classify(rel)
        row = {"path": rel, "manifest_sha256": want, "rule": c["rule"], "group": c.get("group")}
        if c["rule"] != "ALLOW":
            problems.append(f"{c['rule']}: {rel}")
            rows.append(row)
            continue
        p = src_root / rel
        if p.is_symlink() or not p.is_file():
            row["status"] = "MISSING" if not p.exists() else "NOT_A_REGULAR_FILE"
            problems.append(f"{row['status']}: {rel}")
        else:
            got = sha256(p)
            row.update(size=p.stat().st_size, sha256=got, status="OK" if got == want else "SHA_MISMATCH")
            if got != want:
                problems.append(f"SHA_MISMATCH: {rel}")
        row.update(licence=c["licence"], source=c["source"])
        for lic, lic_sha in c["licence_files"]:
            if lic in licence_rows:
                continue
            base = args.repo if lic in ("LICENSE", "NOTICE") else src_root
            lp = Path(base) / lic
            lrow = {"path": lic, "expected_sha256": lic_sha, "for_group": c["group"]}
            if not lp.is_file():
                lrow["status"] = "MISSING"
            else:
                lrow.update(size=lp.stat().st_size, sha256=sha256(lp))
                lrow["status"] = "OK" if lic_sha in (None, lrow["sha256"]) else "SHA_MISMATCH"
            if lrow["status"] != "OK":
                problems.append(f"BLOCKED licence file {lrow['status']}: {lic}")
            licence_rows[lic] = lrow
        rows.append(row)
    ok = [r for r in rows if r.get("status") == "OK"]
    return {"tool": "tools/build_artifact_bundle.py", "manifest": man_src, "manifest_sha256": man_sha,
            "manifest_commit": man.get("commit"), "tracked_rev": args.tracked_rev,
            "tracked_rev_sha": git(args.repo, "rev-parse", args.tracked_rev).strip(),
            "n_manifest_artifacts": len(arts), "n_untracked": len(rows), "n_ok": len(ok),
            "bytes_ok": sum(r["size"] for r in ok), "files": rows, "licence_files": list(licence_rows.values()),
            "problems": problems}


NOTICE_TEXT = """Rubiknetic PR2 artifact bundle (local; PROPOSAL, not a release)

These files are the git-ignored inputs listed in a Rubiknetic run manifest. Unpack at the root of a clone.

- third_party_cad/robot/src/menagerie/ufactory_xarm7/: unchanged files from MuJoCo Menagerie
  (https://github.com/google-deepmind/mujoco_menagerie, ufactory_xarm7/), BSD-3-Clause,
  Copyright (c) 2018, UFACTORY Inc. Licence: third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE.
- third_party_cad/robot/src/xarm_ros2/: unchanged files from UFACTORY xarm_ros2
  (https://github.com/xArm-Developer/xarm_ros2, xarm_description/), BSD-3-Clause,
  Copyright (c) 2018, UFACTORY Inc. Licence: third_party_cad/robot/src/xarm_ros2/LICENSE.
- third_party_cad/robot/g2_meshes/ and third_party_cad/robot/generated/: files derived from the two sources above by
  experiments/P2_robot_model/convert_g2_meshes.py and build_model.py (modified versions). The same BSD-3-Clause
  licence applies; copies are in each folder (LICENSE).
- experiments/*/tables/*.npz: generated by Rubiknetic code; Apache License 2.0 (LICENSE, NOTICE of the repository).

No UFACTORY STEP file, nothing derived from STEP geometry, and no GrabCAD material is included.
Neither UFACTORY nor Google DeepMind endorses this project. BUNDLE_MANIFEST.json lists every file with its SHA-256.
"""


def write_bundle(pl: dict, args) -> Path:
    out = Path(args.out).resolve()
    if inside_git_tree(out):
        raise Refused(f"refusing to write {out}: inside the git working tree {inside_git_tree(out)}")
    if out.exists() and any(out.iterdir()):
        raise Refused(f"refusing to write {out}: exists and is not empty")
    src_root = Path(args.source_root).resolve()
    out.mkdir(parents=True, exist_ok=True)
    entries = []
    copies = [(r["path"], src_root / r["path"], r["group"], r["sha256"]) for r in pl["files"]]
    for lr in pl["licence_files"]:
        base = Path(args.repo) if lr["path"] in ("LICENSE", "NOTICE") else src_root
        dest = ("REPOSITORY_" + lr["path"]) if lr["path"] in ("LICENSE", "NOTICE") else lr["path"]
        copies.append((dest, base / lr["path"], "licence", lr["sha256"]))
    for dest, src, group, want in copies:
        d = out / dest
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, d)                           # contents only; no metadata
        got = sha256(d)
        if got != want:
            raise RuntimeError(f"copy of {src} has SHA-256 {got}, expected {want}")
        entries.append({"path": dest, "size": d.stat().st_size, "sha256": got, "group": group})
    (out / BUNDLE_NOTICE).write_text(NOTICE_TEXT, encoding="utf-8", newline="\n")
    entries.append({"path": BUNDLE_NOTICE, "size": (out / BUNDLE_NOTICE).stat().st_size,
                    "sha256": sha256(out / BUNDLE_NOTICE), "group": "notice"})
    doc = {k: pl[k] for k in ("tool", "manifest", "manifest_sha256", "manifest_commit", "tracked_rev_sha")}
    doc["groups"] = {g["group"]: {"licence": g["licence"], "source": g["source"]} for g in GROUPS}
    doc["files"] = sorted(entries, key=lambda e: e["path"])
    (out / BUNDLE_MANIFEST).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                                       newline="\n")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--manifest-rev", default="main")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--tracked-rev", default="HEAD")
    ap.add_argument("--source-root", type=Path)
    ap.add_argument("--list", action="store_true", help="print every file of the plan")
    ap.add_argument("--json", type=Path, help="write the plan as JSON (outside any git working tree)")
    ap.add_argument("--write", action="store_true", help="copy the bundle (needs --out); default: dry run")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    a.repo = a.repo.resolve()
    a.source_root = (a.source_root or a.repo).resolve()
    try:
        if a.write and not a.out:
            raise Refused("--write needs --out")
        for p in (a.out, a.json):
            if p is not None and inside_git_tree(Path(p).resolve()):
                raise Refused(f"refusing {p}: inside a git working tree (bundles stay outside every repository)")
        try:
            pl = plan(a)
        except subprocess.CalledProcessError as e:
            print(f"git failed: {e.cmd}: {e.stderr}", file=sys.stderr)
            return 2
        print(f"manifest: {pl['manifest']} (sha256 {pl['manifest_sha256'][:16]}..., run commit "
              f"{pl['manifest_commit']})")
        print(f"tracked at {pl['tracked_rev']} ({pl['tracked_rev_sha'][:12]}): "
              f"{pl['n_manifest_artifacts'] - pl['n_untracked']} of {pl['n_manifest_artifacts']} artifacts "
              f"(not bundled); untracked: {pl['n_untracked']}; OK: {pl['n_ok']} ({pl['bytes_ok']:,} bytes)")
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
                print(f"    {r.get('status', r['rule']):12s} {r.get('size', 0):>9,} {r.get('sha256', '-')[:16]} "
                      f"{r['path']}")
        if a.json:
            a.json.write_text(json.dumps(pl, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            print(f"plan written: {a.json}")
        if pl["problems"]:
            print(f"REFUSED: {len(pl['problems'])} problem(s):")
            for p in pl["problems"]:
                print(f"  - {p}")
            return 2
        if not a.write:
            print(f"DRY RUN: nothing copied. With --write --out DIR the bundle would hold {pl['n_ok']} artifacts, "
                  f"{len(pl['licence_files'])} licence files, {BUNDLE_NOTICE} and {BUNDLE_MANIFEST}.")
            return 0
        out = write_bundle(pl, a)
        print(f"bundle written: {out}")
        return 0
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
