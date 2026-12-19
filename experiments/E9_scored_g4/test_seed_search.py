"""Tests of seed_search.py (G1) on synthetic trees and a synthetic git repository; fake block 990000-990999 (draws
1490000+), outside every registered range. No MuJoCo, no simulation, no read of the real pilot_r2 run or logs.

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest -q -rA \
      -p no:cacheprovider experiments/E9_scored_g4/test_seed_search.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import seed_search as S  # noqa: E402

LO, HI = 990000, 990999
BLOCK = S.Block(LO, HI, 500000, 1000, 5)


def _w(root: Path, rel: str, text: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _clean_tree(root: Path) -> Path:
    """A tree whose only block mentions are registration text (REVIEW) and hashes."""
    _w(root, "docs/DECISION_LOG.md", "| ID | Decision |\n|---|---|\n| P-999 | test block 990000-990999 approved |\n")
    _w(root, "experiments/X/PREREG.md", "Scored block: 990000-990999 (draws 1490000-1490999).\n")
    _w(root, "experiments/X/results/LEDGER.txt",
       "X/s28100.json sha256 0a1b2c3d4e990005f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1\n")
    _w(root, "experiments/X/tool.py", "DRAW_OFFSET, DRAW_STEP = 500000, 1000\nfor s in range(989000, 990000):\n"
       "    pass\n")
    _w(root, "experiments/E9_scored_g4/pilot_r2/trials.json",
       json.dumps({"mode": "smoke", "trials": [{"seed": 28151, "draw_seed": 528151}]}))
    return root


def _run(root: Path, **kw) -> dict:
    return S.search(BLOCK, root, branches=kw.pop("branches", False), **kw)


def test_block_spaces_and_overlap():
    assert BLOCK.space_of(990000) == "seed" and BLOCK.space_of(1490999) == "draw r=0"
    assert BLOCK.space_of(1495000) == "draw r=5" and BLOCK.space_of(1496000) is None
    assert BLOCK.space_of(989999) is None and BLOCK.overlaps(989990, 990003) == "seed"
    assert BLOCK.overlaps(1, 2) is None


def test_clean_tree_passes_with_review_hits_only(tmp_path):
    rep = _run(_clean_tree(tmp_path))
    assert rep["verdict"] == "PASS" and rep["counts"]["strong_unacknowledged"] == 0
    kinds = {(e["path"], e["kind"]) for e in rep["review"]}
    assert ("docs/DECISION_LOG.md", "approval") in kinds and ("experiments/X/PREREG.md", "text_range") in kinds
    appr = next(e for e in rep["review"] if e["kind"] == "approval")
    assert appr["rows"] == ["P-999"] and appr["where"] == "docs/DECISION_LOG.md:3"
    assert not any(e["path"].endswith("LEDGER.txt") for e in rep["review"] + rep["strong"])   # hash substring
    assert rep["stats"]["hash_substrings_skipped"] >= 1
    assert not any(e["path"] == "experiments/X/tool.py" for e in rep["review"])   # range(989000, 990000): end excl.
    assert "500000" in rep["offsets_found"]
    assert rep["pr2"]["seeds"] == [28151] and rep["pr2"]["disjoint_from_block"] is True


@pytest.mark.parametrize("rel,text,kind", [
    ("experiments/D28_g4_planner/results/compiled/x/seq_1490005.json", "{}", "plan_filename"),
    ("experiments/E/results/G4-1/s990007.json", "{}", "record_filename"),
    ("experiments/E/results/trace_990008_T1.npz", "", "record_filename"),
    ("experiments/E/trials.json", json.dumps({"trials": [{"seed": 990010, "draw_seed": 1490010}]}),
     "json_seed_field"),
    ("experiments/E/MANIFEST.json", json.dumps({"config": {"seed_ranges": [[989000, 991000]]}}), "json_seed_range"),
    ("experiments/E/summary.json", json.dumps({"records": [{"plan": "a/b/seq_1492011.json"}]}), "json_plan_ref"),
    ("experiments/E/verdict.json", json.dumps({"per_trial": {"G4-1/s990012": {"pass": True}}}), "json_key_name"),
    ("experiments/E/results/LEDGER.txt", "G4-1/s990013.json sha256 abc\n", "ledger_line"),
    ("experiments/D/compiled/seq_1490000.json", json.dumps({"meta": {"seed": 1495020}}), "json_seed_field"),
])
def test_strong_evidence_fails(tmp_path, rel, text, kind):
    root = _clean_tree(tmp_path)
    _w(root, rel, text)
    rep = _run(root)
    assert rep["verdict"] == "FAIL"
    assert any(e["kind"] == kind and e["path"] == rel for e in rep["strong"]), rep["strong"]


def test_draw_image_beyond_rmax_is_not_a_hit(tmp_path):
    root = _clean_tree(tmp_path)
    _w(root, "experiments/D/compiled/seq_1496000.json", "{}")          # r = 6 > rmax 5
    assert _run(root)["verdict"] == "PASS"
    assert S.search(S.Block(LO, HI, 500000, 1000, 6), root, branches=False)["verdict"] == "FAIL"


def test_strong_hit_reports_file_and_line(tmp_path):
    root = _clean_tree(tmp_path)
    _w(root, "experiments/E/trials.json", '{\n "trials": [\n  {"exp": "G4-1", "seed": 990014}\n ]\n}\n')
    e = next(e for e in _run(root)["strong"] if e["path"] == "experiments/E/trials.json")
    assert e["where"] == "experiments/E/trials.json:3" and e["values"] == ["990014"]


def test_pr2_counts_from_committed_trials_json(tmp_path):
    root = _clean_tree(tmp_path)
    _w(root, S.PR2_TRIALS_REL, json.dumps({"trials": [{"seed": 990100, "draw_seed": 1490100}]}))
    rep = _run(root)
    assert rep["verdict"] == "FAIL" and rep["pr2"]["disjoint_from_block"] is False
    assert any(e["kind"] == "pr2_trial" for e in rep["strong"])


def test_forbidden_folders_are_never_opened_or_listed(tmp_path):
    root = _clean_tree(tmp_path)
    for f in S.FORBIDDEN_REL:
        _w(root, f"{f}/results/PR2/s990001.json", json.dumps({"seed": 990001}))
        _w(root, f"{f}/start1.log", "seed 990002\n")
    seen = []

    def hook(event, args):
        if event in ("open", "os.scandir", "os.listdir") and args and isinstance(args[0], (str, bytes, Path)):
            seen.append(str(args[0]))

    sys.addaudithook(hook)                       # cannot be removed; it only records
    n0 = len(seen)
    rep = _run(root)
    touched = [p for p in seen[n0:] if "pilot_r2/run" in p.replace("\\", "/") or "pilot_r2/logs" in p.replace("\\", "/")]
    assert touched == [] and rep["verdict"] == "PASS"
    assert rep["never_read"] == list(S.FORBIDDEN_REL)


def test_refuses_a_root_inside_a_forbidden_folder(tmp_path, capsys):
    root = _clean_tree(tmp_path)
    inner = root / "experiments/E9_scored_g4/pilot_r2/run"
    inner.mkdir(parents=True)
    with pytest.raises(S.Refused):
        S.search(BLOCK, inner, branches=False)
    assert S.main(["--seeds", f"{LO}-{HI}", "--root", str(root), "--no-branches", "--names-root", str(inner)]) == 2
    assert S.main(["--seeds", f"{LO}-{HI}", "--root", str(root), "--no-branches",
                   "--out", str(root / "experiments/E9_scored_g4/pilot_r2/logs/x.json")]) == 2
    assert "REFUSED" in capsys.readouterr().err


def test_acknowledged_and_own_entries(tmp_path):
    root = _clean_tree(tmp_path)
    _w(root, "experiments/D28_g4_planner/results/coverage_x.json", json.dumps({"seeds": [1490001, 1490002]}))
    assert _run(root)["verdict"] == "FAIL"
    ack = _w(tmp_path / "cfg", "ack.json", json.dumps([{"path": "experiments/D28_g4_planner/results/coverage_x.json",
                                                         "note": "planner-only", "source": "test"}]))
    rep = _run(root, ack_file=ack)
    assert rep["verdict"] == "PASS" and rep["acknowledged"][0]["ack"] == "planner-only [test]"
    _w(root, "experiments/E9_scored_g4/scored_trials.json", json.dumps({"trials": [{"seed": 990000}]}))
    assert _run(root, ack_file=ack)["verdict"] == "FAIL"
    assert _run(root, ack_file=ack, own=["experiments/E9_scored_g4/scored_trials.json"])["verdict"] == "PASS"
    bad = _w(tmp_path / "cfg", "bad.json", json.dumps([{"path": "x"}]))
    with pytest.raises(S.Refused, match="note"):
        _run(root, ack_file=bad)


def test_builtin_acknowledged_entries_cite_the_prereg_and_exist():
    for a in S.ACKNOWLEDGED:
        assert "§3.4" in a["source"]
        assert (REPO / a["path"]).is_file(), a["path"]
    prereg = (HERE / "PREREG_REV3_CANDIDATE.md").read_text(encoding="utf-8")
    assert "coverage_x56_533000.json" in prereg and "tests/test_g4_criteria.py" in prereg


def test_names_root_reads_file_names_only(tmp_path):
    root = _clean_tree(tmp_path / "a")
    other = tmp_path / "b"
    _w(other, "results/x/s990020.json", "not read")
    _w(other, "notes.md", "990021 is mentioned but names-only roots are not read")
    rep = S.search(BLOCK, root, names_roots=[other], branches=False)
    assert rep["verdict"] == "FAIL"
    assert [e["path"] for e in rep["strong"]] == ["results/x/s990020.json"]
    assert rep["strong"][0]["source"].startswith("names:")


def _git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                        "-C", str(repo), *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_branch_scan_finds_a_use_on_another_branch_and_skips_forbidden_paths(tmp_path):
    repo = _clean_tree(tmp_path / "repo")
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "checkout", "-q", "-b", "side")
    _w(repo, "experiments/E9_scored_g4/pilot_r2/run/results/PR2/s990003.json", json.dumps({"seed": 990003}))
    _w(repo, "experiments/E9_scored_g4/pilot_r2/logs/start1.log", "990004\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "forbidden paths only")
    _git(repo, "checkout", "-q", "main")
    for f in S.FORBIDDEN_REL:                    # the work tree of main has no such files after checkout
        assert not (repo / f).exists()
    rep = S.search(BLOCK, repo, branches=True)
    assert rep["verdict"] == "PASS" and set(rep["stats"]["branches"]) == {"main", "side"}
    _git(repo, "checkout", "-q", "-b", "other")
    _w(repo, "experiments/D28_g4_planner/results/compiled/z/seq_1491005.json", json.dumps({"meta": {"seed": 1491005}}))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "a plan in the block")
    _git(repo, "checkout", "-q", "main")
    rep = S.search(BLOCK, repo, branches=True)
    assert rep["verdict"] == "FAIL"
    srcs = {(e["source"], e["kind"]) for e in rep["strong"]}
    assert ("branch:other", "plan_filename") in srcs and ("branch:other", "json_seed_field") in srcs
    assert not any("pilot_r2/run" in e["path"] or "pilot_r2/logs" in e["path"] for e in rep["strong"] + rep["review"])


def test_cli_exit_codes_and_report(tmp_path, capsys):
    root = _clean_tree(tmp_path / "t")
    out = tmp_path / "rep.json"
    assert S.main(["--seeds", f"{LO}-{HI}", "--root", str(root), "--no-branches", "--out", str(out)]) == 0
    assert json.loads(out.read_text())["verdict"] == "PASS"
    assert "**PASS**" in capsys.readouterr().out
    _w(root, "experiments/E/results/s990030.json", "{}")
    assert S.main(["--seeds", f"{LO}-{HI}", "--root", str(root), "--no-branches"]) == 1
    assert S.main(["--seeds", f"{HI}-{LO}", "--root", str(root), "--no-branches"]) == 2


def test_no_mujoco_loaded():
    assert "mujoco" not in sys.modules
