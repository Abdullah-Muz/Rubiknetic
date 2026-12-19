"""D52: attempt registry (chain, heads file, anchor), dirty-tree detection on a throwaway git repository, and static
guards (no mujoco import at module level, no file under the G2-frozen cube_logic package, no edit of existing files)."""
from __future__ import annotations

import ast
import shutil
import subprocess
from pathlib import Path

import pytest

from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import runner as R

PKG = Path(A.__file__).resolve().parent
HERE = Path(__file__).resolve().parent


def _reg(tmp_path):
    reg = tmp_path / "G5_RUN_ATTEMPTS.jsonl"
    a1 = A.declare_attempt(reg, "a" * 64, "smoke", "S2", tmp_path / "r1", "t1")
    a2 = A.declare_attempt(reg, "b" * 64, "smoke", "S2", tmp_path / "r2", "t2")
    return reg, a1, a2


def test_registry_chain_heads_and_anchor(tmp_path):
    reg, a1, a2 = _reg(tmp_path)
    assert A.heads_path(reg).name == "G5_RUN_ATTEMPTS.heads.jsonl"
    probs = []
    assert len(A.read_registry(reg, probs)) == 2 and probs == [] and A.heads_problems(reg) == []
    anc = A.registry_anchor(reg, a2["attempt_id"])
    assert anc["seq"] == 2
    lines = reg.read_bytes().splitlines(keepends=True)
    reg.write_bytes(lines[1])                                   # drop line 1
    probs = []
    A.read_registry(reg, probs)
    assert probs and A.heads_problems(reg)
    assert A.registry_anchor(reg, a2["attempt_id"]) != anc


def test_consistent_rewrite_of_registry_is_caught_by_heads(tmp_path):
    """Dropping line 1 and recomputing the in-file chain defeats the chain; the heads file still catches it."""
    reg, a1, a2 = _reg(tmp_path)
    import json
    obj = json.loads(reg.read_bytes().splitlines()[1])
    obj["prev_registry_sha256"] = A.sha(b"")
    obj["seq"] = 1
    reg.write_bytes((json.dumps(obj, sort_keys=True) + "\n").encode())
    probs = []
    A.read_registry(reg, probs)
    assert probs == []                                          # the in-file chain is satisfied again
    assert A.heads_problems(reg)                                # the heads file is not


def test_unlogged_append_and_missing_heads_are_caught(tmp_path):
    reg, a1, a2 = _reg(tmp_path)
    import json
    raw = reg.read_bytes()
    reg.write_bytes(raw + (json.dumps({"seq": 3, "prev_registry_sha256": A.sha(raw)}, sort_keys=True) + "\n").encode())
    assert any("heads file counts" in p for p in A.heads_problems(reg))
    A.heads_path(reg).unlink()
    assert any("no heads file" in p for p in A.heads_problems(reg))


def test_attempt_problems_for_a_folder(tmp_path):
    reg, a1, a2 = _reg(tmp_path)
    starts = [{"attempt_id": a1["attempt_id"], "registry_anchor": A.registry_anchor(reg, a1["attempt_id"])}]
    assert A.attempt_problems(reg, "a" * 64, tmp_path / "r1", starts)[0] == []
    assert any("another registered list" in p for p in A.attempt_problems(reg, "b" * 64, tmp_path / "r1", starts)[0])
    assert any("not this folder" in p for p in A.attempt_problems(reg, "a" * 64, tmp_path / "rX", starts)[0])
    assert any("no attempt id" in p for p in A.attempt_problems(reg, "a" * 64, tmp_path / "r1", [{}])[0])
    bad = [{"attempt_id": a1["attempt_id"], "registry_anchor": {"seq": 9}}]
    assert any("rewritten" in p for p in A.attempt_problems(reg, "a" * 64, tmp_path / "r1", bad)[0])


GIT = shutil.which("git")


@pytest.mark.skipif(GIT is None, reason="git not available")
def test_tree_status_on_a_throwaway_repository(tmp_path):
    """A fresh repository made by this process's git (WSL git cannot read the Windows-created worktree)."""
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text("x = 1\n")
    (root / "docs.md").write_text("d\n")
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
           "HOME": str(tmp_path), "PATH": "/usr/bin:/bin"}
    for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "init"]):
        subprocess.run([GIT, "-C", str(root), *cmd], check=True, env=env, capture_output=True)
    assert R.tree_status(root) == []
    assert len(R.git_head(root)) == 40
    (root / "third_party_cad").mkdir()
    (root / "third_party_cad" / "big.stl").write_text("x")              # untracked outside the code paths: ignored
    (root / "experiments" / "D52_g5_scored" / "results").mkdir(parents=True)
    (root / "experiments" / "D52_g5_scored" / "results" / "r.json").write_text("{}")   # results folder: ignored
    assert R.tree_status(root) == []
    (root / "src" / "new.py").write_text("y = 2\n")                     # untracked code: dirty
    assert any("src/new.py" in x for x in R.tree_status(root))
    (root / "src" / "new.py").unlink()
    (root / "docs.md").write_text("changed\n")                          # tracked change anywhere: dirty
    assert any("docs.md" in x for x in R.tree_status(root))


def test_no_module_level_mujoco_import_in_the_package():
    for p in sorted(PKG.glob("*.py")):
        tree = ast.parse(p.read_text())
        for node in tree.body:
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            assert not any(n.split(".")[0] == "mujoco" for n in names), p.name


def test_package_lives_outside_frozen_paths():
    assert "cube_logic" not in PKG.parts and PKG.name == "g5_scoring"
    assert HERE.name == "D52_g5_scored"


def test_code_hashes_cover_the_package_and_skip_tests():
    root = PKG.parents[2]
    h = R.code_hashes(root)
    assert "src/rubiknetic/g5_scoring/verdict.py" in h and "experiments/D27_colour_reader/legality.py" in h
    assert "experiments/D52_g5_scored/fake_executor.py" in h
    assert not any(Path(k).name.startswith(("test_", "conftest")) for k in h)
