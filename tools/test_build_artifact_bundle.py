"""Tests of tools/build_artifact_bundle.py on tiny synthetic git repositories (no MuJoCo, no network).

Only the dry run and the refusal paths are exercised: no test copies a bundle, and no real third-party or
project-generated artifact is read (the classification of the 35 real PR2 paths is checked from the path list in
docs/G7_ARTIFACT_DISTRIBUTION_PROPOSAL.md, Appendix A; the files themselves are not opened). Everything is written
inside pytest's tmp_path. Run (WSL or any shell with git, repository root):
  python -B -m pytest -q -p no:cacheprovider tools/test_build_artifact_bundle.py
Like tools/test_make_release_archive.py, this file is outside pytest's testpaths (tests/), so it runs by hand only.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_artifact_bundle as M  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = REPO_ROOT / "docs" / "G7_ARTIFACT_DISTRIBUTION_PROPOSAL.md"

TABLE = "experiments/D8_alignment/results/tables/tilt_demo.npz"
MEN_FILE = "third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link1.stl"
TRACKED_ART = "experiments/E9_demo/plans/plan_s1.json"


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                        "-C", str(repo), *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _write(root: Path, rel: str, data: bytes) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def _tree(root: Path) -> set[str]:
    return {str(p.relative_to(root)) for p in root.rglob("*") if ".git" not in p.relative_to(root).parts}


@pytest.fixture()
def env(tmp_path):
    """A synthetic repository: LICENSE, NOTICE and one manifest artifact tracked; a table untracked (git-ignored)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _write(repo, "LICENSE", b"Apache License 2.0 (synthetic)\n")
    _write(repo, "NOTICE", b"synthetic notice\n")
    _write(repo, ".gitignore", b"third_party_cad/\nexperiments/*/results/tables/\n")
    _write(repo, TRACKED_ART, b"{}\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "init")
    table = b"\x93NUMPY synthetic table"
    _write(repo, TABLE, table)
    out = tmp_path / "outside"
    out.mkdir()
    return {"tmp": tmp_path, "repo": repo, "out": out, "table_sha": _sha(table)}


def _manifest(env, arts: dict) -> Path:
    p = env["out"] / f"manifest_{len(list(env['out'].iterdir()))}.json"
    p.write_text(json.dumps({"commit": "synthetic", "artifacts": arts}), encoding="utf-8")
    return p


def _run(env, man: Path, *extra: str) -> int:
    return M.main(["--repo", str(env["repo"]), "--manifest", str(man), "--source-root", str(env["repo"]), *extra])


# ---------------------------------------------------------------- classification (pure; no files read)

@pytest.mark.parametrize("rel", [
    "third_party_cad/robot/g2_step_derived/step_measurements.json",
    "third_party_cad/robot/g2_step_derived/g2_with_fingers.glb",
    "third_party_cad/robot/src/ufactory_g2_step/g2_3d_with_fingers.zip",            # the real STEP-zip folder
    "third_party_cad/robot/src/ufactory_g2_step/Gripper G2 AG1200 20250710.STEP",
    "third_party_cad/robot/gripper.step", "third_party_cad/robot/gripper.STEP", "a/b.stp", "a/b.STP",
    "third_party_cad/Assembled_Rubiks_Cube.glb", "rotatable-rubik-s-cube-3-x-3-x-3-1.snapshot.54.zip",
    "third_party_cad/m3_hulls_t0.01.json", ".env", ".env.local", "sub/.env", "keys/id.pem", "keys/id.key",
    # DENY wins even inside an ALLOW group's folder
    "third_party_cad/robot/generated/model.glb", "third_party_cad/robot/src/menagerie/ufactory_xarm7/x.step",
    "experiments/D8_alignment/results/tables/m3_hulls_t0.03.npz",
])
def test_deny_rule(rel):
    assert M.classify(rel)["rule"] == "DENY"


@pytest.mark.parametrize("rel", [
    "third_party_cad/other/thing.stl",                         # an unknown source folder
    "third_party_cad/robot/SOURCES.md",                        # provenance notes are not a bundle group
    "experiments/D8_alignment/results/tables/table.json",      # only .npz tables are a group
    "runs/x/out.json",
])
def test_unclassified(rel):
    assert M.classify(rel)["rule"] == "UNCLASSIFIED"


def _appendix_paths() -> list[str]:
    text = PROPOSAL.read_text(encoding="utf-8")
    sec = text.split("## Appendix A.", 1)[1]
    return re.findall(r"^\| ((?:experiments|third_party_cad)/\S+) \| \d+ \| [0-9a-f]{64} \|$", sec, flags=re.M)


def test_the_35_pr2_paths_are_allowed_in_the_documented_groups():
    paths = _appendix_paths()
    assert len(paths) == 35 and len(set(paths)) == 35
    groups: dict[str, int] = {}
    for rel in paths:
        c = M.classify(rel)
        assert c["rule"] == "ALLOW", rel
        groups[c["group"]] = groups.get(c["group"], 0) + 1
    assert groups == {"menagerie": 9, "xarm_ros2": 16, "g2_meshes": 7, "generated": 2, "tables": 1}


def test_licence_shas_match_the_proposal():
    text = PROPOSAL.read_text(encoding="utf-8").replace("\n", "")
    assert M.SHA_MEN_LIC in text and M.SHA_XR2_LIC in text


def test_tool_has_no_network_code_and_notice_states_exclusions():
    tree = ast.parse(Path(M.__file__).read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    assert not mods & {"socket", "urllib", "http", "requests", "ftplib", "smtplib", "ssl", "urllib3"}
    assert "No UFACTORY STEP file" in M.NOTICE_TEXT and "no GrabCAD material" in M.NOTICE_TEXT
    assert "endorses" in M.NOTICE_TEXT and "BSD-3-Clause" in M.NOTICE_TEXT and "Apache License 2.0" in M.NOTICE_TEXT


# ---------------------------------------------------------------- dry run on a synthetic repository

def test_dry_run_ok_writes_nothing_but_the_plan(env, capsys):
    man = _manifest(env, {TRACKED_ART: _sha(b"{}\n"), TABLE: env["table_sha"]})
    before_repo, before_tmp = _tree(env["repo"]), _tree(env["tmp"])
    plan_json = env["out"] / "plan.json"
    assert _run(env, man, "--list", "--json", str(plan_json)) == 0
    out = capsys.readouterr().out
    assert "DRY RUN: nothing copied" in out
    assert _tree(env["repo"]) == before_repo
    assert _tree(env["tmp"]) - before_tmp == {str(plan_json.relative_to(env["tmp"]))}
    pl = json.loads(plan_json.read_text(encoding="utf-8"))
    assert pl["n_manifest_artifacts"] == 2 and pl["n_untracked"] == 1 and pl["n_ok"] == 1
    assert [f["path"] for f in pl["files"]] == [TABLE]                       # the tracked artifact is not bundled
    assert pl["files"][0]["group"] == "tables" and pl["files"][0]["status"] == "OK"
    assert sorted(lr["path"] for lr in pl["licence_files"]) == ["LICENSE", "NOTICE"]
    assert all(lr["status"] == "OK" for lr in pl["licence_files"]) and pl["problems"] == []


def test_denied_file_refused_even_when_present_with_matching_hash(env, capsys):
    data = b"step-derived numbers"
    rel = "third_party_cad/robot/g2_step_derived/step_measurements.json"
    _write(env["repo"], rel, data)
    man = _manifest(env, {rel: _sha(data), TABLE: env["table_sha"]})
    assert _run(env, man) == 2
    out = capsys.readouterr().out
    assert f"DENY: {rel}" in out and "DRY RUN" not in out


def test_unclassified_refused(env, capsys):
    rel = "third_party_cad/other/thing.stl"
    _write(env["repo"], rel, b"solid x")
    assert _run(env, _manifest(env, {rel: _sha(b"solid x")})) == 2
    assert f"UNCLASSIFIED: {rel}" in capsys.readouterr().out


def test_missing_and_mismatched_artifacts_refused(env, capsys):
    man = _manifest(env, {TABLE: "0" * 64, "experiments/D8_alignment/results/tables/absent.npz": "1" * 64})
    assert _run(env, man) == 2
    out = capsys.readouterr().out
    assert f"SHA_MISMATCH: {TABLE}" in out and "MISSING: experiments/D8_alignment/results/tables/absent.npz" in out


def test_symlinked_artifact_refused(env, capsys):
    link = env["repo"] / "experiments/D8_alignment/results/tables/link.npz"
    try:
        link.symlink_to(env["repo"] / TABLE)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")
    assert _run(env, _manifest(env, {"experiments/D8_alignment/results/tables/link.npz": env["table_sha"]})) == 2
    assert "NOT_A_REGULAR_FILE" in capsys.readouterr().out


def test_licence_file_with_other_text_blocks_the_group(env, capsys):
    data = b"synthetic mesh"
    _write(env["repo"], MEN_FILE, data)
    _write(env["repo"], M.MEN_LIC, b"not the UFACTORY licence\n")
    assert _run(env, _manifest(env, {MEN_FILE: _sha(data)})) == 2
    assert f"BLOCKED licence file SHA_MISMATCH: {M.MEN_LIC}" in capsys.readouterr().out


def test_missing_licence_file_blocks_the_group(env, capsys):
    data = b"synthetic mesh"
    _write(env["repo"], MEN_FILE, data)
    assert _run(env, _manifest(env, {MEN_FILE: _sha(data)})) == 2
    assert f"BLOCKED licence file MISSING: {M.MEN_LIC}" in capsys.readouterr().out


def test_group_passes_when_licence_hash_matches(env, capsys, monkeypatch):
    lic = b"synthetic BSD text\n"
    groups = tuple({**g, "licence_files": ((M.MEN_LIC, _sha(lic)),)} if g["group"] == "menagerie" else g
                   for g in M.GROUPS)
    monkeypatch.setattr(M, "GROUPS", groups)
    data = b"synthetic mesh"
    _write(env["repo"], MEN_FILE, data)
    _write(env["repo"], M.MEN_LIC, lic)
    assert _run(env, _manifest(env, {MEN_FILE: _sha(data)})) == 0
    out = capsys.readouterr().out
    assert "ALLOW        menagerie    1 files" in out and "DRY RUN" in out


# ---------------------------------------------------------------- refusals before any work

def test_write_without_out_refused(env, capsys):
    assert _run(env, _manifest(env, {TABLE: env["table_sha"]}), "--write") == 1
    assert "--write needs --out" in capsys.readouterr().err


@pytest.mark.parametrize("flag", ["--out", "--json"])
def test_outputs_inside_a_git_tree_refused(env, capsys, flag):
    target = env["repo"] / "sub" / "bundle"
    extra = ["--write", "--out", str(target)] if flag == "--out" else ["--json", str(target)]
    assert _run(env, _manifest(env, {TABLE: env["table_sha"]}), *extra) == 1
    assert "inside a git working tree" in capsys.readouterr().err
    assert not (env["repo"] / "sub").exists()


def test_non_empty_out_refused_before_copying(env, capsys):
    out = env["out"] / "bundle"
    out.mkdir()
    (out / "keep.txt").write_text("x", encoding="utf-8")
    assert _run(env, _manifest(env, {TABLE: env["table_sha"]}), "--write", "--out", str(out)) == 1
    assert "exists and is not empty" in capsys.readouterr().err
    assert sorted(p.name for p in out.iterdir()) == ["keep.txt"]


def test_git_failure_reported_as_exit_2(env, capsys):
    rc = M.main(["--repo", str(env["repo"]), "--manifest", str(_manifest(env, {})), "--tracked-rev", "no-such-rev"])
    assert rc == 2
    assert "git failed" in capsys.readouterr().err
