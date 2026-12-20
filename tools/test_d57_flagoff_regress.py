"""Tests of tools/d57_flagoff_regress.py with synthetic files in tmp_path (no MuJoCo, no tour). Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q tools/test_d57_flagoff_regress.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d57_flagoff_regress as R  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
CMP = REPO / "experiments" / "D28_g4_planner" / "cmp_prefix.py"      # the PR2 tool (same blob as the checkout's)
SEQ = REPO / "experiments" / "D28_g4_planner" / "seq_tour.py"
TAG = "29899_c1"


def _run_dir(d: Path, rows=50, tweak=None, tour_extra=None, wall=100.0, keep=None):
    d.mkdir(parents=True)
    rng = np.random.default_rng(1)
    tr = rng.standard_normal((rows, 7))
    sig = {"q": rng.standard_normal((rows, 3)), "f": rng.standard_normal(rows), "phases": np.array(["a", "b"])}
    if tweak == "signal":
        sig["f"] = sig["f"].copy()
        sig["f"][rows // 2] += 1e-15
    if keep is not None:                                   # a run stopped earlier: the first `keep` rows
        tr = tr[:keep]
        sig = {k: (v if k == "phases" else v[:keep]) for k, v in sig.items()}
    np.savez(d / f"trace_{TAG}.npz", tr=tr)
    np.savez(d / f"signals_{TAG}.npz", **sig)
    rec = {"seed": 29899, "handoffs_completed": 5, "harness_error": None, "residual_end_max_deg": 0.8778994844535201,
           "nan_field": float("nan"), "wall_s": wall}
    rec.update(tour_extra or {})
    (d / f"tour_{TAG}.json").write_text(json.dumps(rec, indent=1))


def _pre(d: Path, ref=True, new=True):
    (d / "precheck_ref.json").write_text(json.dumps({"pass": ref, "git": {"head": "x"}}))
    (d / "precheck_new.json").write_text(json.dumps({"pass": new, "git": {"head": "y"}}))


def _compare(d: Path):
    rc = R.main(["compare", "--dir", str(d), "--cmp", str(CMP)])
    v = json.loads((d / "verdict.json").read_text()) if (d / "verdict.json").exists() else None
    return rc, v


def test_identical_runs_pass_and_wall_s_ignored(tmp_path):
    _run_dir(tmp_path / "ref", wall=2812.5)
    _run_dir(tmp_path / "new", wall=2999.0)
    _pre(tmp_path)
    rc, v = _compare(tmp_path)
    assert rc == 0 and v["verdict"] == "PASS" and v["reasons"] == []
    assert v["cmp_prefix"]["new_vs_ref"]["pass"] and v["cmp_prefix"]["ref_vs_new"]["pass"]
    assert v["tour_equal_except_wall_s"] and v["wall_s"] == {"ref": 2812.5, "new": 2999.0}


def test_one_bit_in_a_signal_fails(tmp_path):
    _run_dir(tmp_path / "ref")
    _run_dir(tmp_path / "new", tweak="signal")
    _pre(tmp_path)
    rc, v = _compare(tmp_path)
    assert rc == 1 and "cmp_prefix new_vs_ref failed" in v["reasons"] and "cmp_prefix ref_vs_new failed" in v["reasons"]


def test_shorter_new_run_fails_in_the_reverse_direction(tmp_path):
    """A NEW run that is a strict prefix passes NEW->REF only; both directions are required (equal row counts)."""
    _run_dir(tmp_path / "ref", rows=50)
    _run_dir(tmp_path / "new", keep=40)
    _pre(tmp_path)
    rc, v = _compare(tmp_path)
    assert rc == 1 and v["cmp_prefix"]["new_vs_ref"]["pass"] and not v["cmp_prefix"]["ref_vs_new"]["pass"]


@pytest.mark.parametrize("extra,reason", [
    ({"handoffs_completed": 4}, "differs (except wall_s); first differing keys ['handoffs_completed']"),
    ({"optA": None}, "new tour has key(s) ['optA']"),
    ({"optA_log": []}, "new tour has key(s) ['optA_log']"),
    ({"harness_error": "ValueError: x"}, "new tour has a harness_error"),
])
def test_tour_record_rules(tmp_path, extra, reason):
    _run_dir(tmp_path / "ref")
    _run_dir(tmp_path / "new", tour_extra=extra)
    _pre(tmp_path)
    rc, v = _compare(tmp_path)
    assert rc == 1 and any(reason in r for r in v["reasons"]), v["reasons"]


def test_harness_error_in_both_fails_even_if_equal(tmp_path):
    _run_dir(tmp_path / "ref", tour_extra={"harness_error": "E"})
    _run_dir(tmp_path / "new", tour_extra={"harness_error": "E"})
    _pre(tmp_path)
    rc, v = _compare(tmp_path)
    assert rc == 1 and "ref tour has a harness_error" in v["reasons"] and "new tour has a harness_error" in v["reasons"]


@pytest.mark.parametrize("ref,new", [(False, True), (True, False)])
def test_failed_precheck_fails(tmp_path, ref, new):
    _run_dir(tmp_path / "ref")
    _run_dir(tmp_path / "new")
    _pre(tmp_path, ref, new)
    rc, v = _compare(tmp_path)
    assert rc == 1 and any("precheck" in r for r in v["reasons"])


def test_missing_file_cannot_compare(tmp_path):
    _run_dir(tmp_path / "ref")
    _pre(tmp_path)
    rc, v = _compare(tmp_path)
    assert rc == 2 and v is None


def _fake_root(tmp_path, seq_bytes, art=b"model"):
    root = tmp_path / "root"
    (root / "experiments" / "D28_g4_planner").mkdir(parents=True)
    (root / R.SEQ_REL).write_bytes(seq_bytes)
    (root / "third_party_cad").mkdir()
    (root / "third_party_cad" / "m.xml").write_bytes(art)
    man = tmp_path / "MANIFEST.json"
    man.write_text(json.dumps({"commit": "2276c24", "artifacts": {
        "third_party_cad/m.xml": hashlib.sha256(b"model").hexdigest(),
        "src/x.py": "0" * 64,                                         # .py: not an artifact (not checked)
        "experiments/D28_g4_planner/results/compiled/p.json": "0" * 64}}))  # compiled plan: not checked
    (root / ".git").mkdir()
    (root / ".git" / "HEAD").write_text("2276c247782d8b2cc96298f9b75b7ba79af4352c\n")
    return root, man


def test_precheck_ref_pass_with_pr2_seq_tour(tmp_path):
    assert R.git_blob_id(SEQ.read_bytes()) == R.PR2_SEQ_BLOB     # this branch's seq_tour.py is PR2's
    root, man = _fake_root(tmp_path, SEQ.read_bytes())
    out = tmp_path / "o" / "precheck_ref.json"
    assert R.main(["precheck", "--role", "ref", "--root", str(root), "--manifest", str(man), "--out", str(out)]) == 0
    res = json.loads(out.read_text())
    assert res["pass"] and res["artifacts"]["checked"] == 1
    assert res["git"]["commit"] == "2276c247782d8b2cc96298f9b75b7ba79af4352c"


@pytest.mark.parametrize("seq,art", [(b"# not pr2\n", b"model"), (None, b"drifted")])
def test_precheck_ref_fails_on_other_controller_or_drifted_artifact(tmp_path, seq, art):
    root, man = _fake_root(tmp_path, seq if seq is not None else SEQ.read_bytes(), art)
    out = tmp_path / "precheck_ref.json"
    assert R.main(["precheck", "--role", "ref", "--root", str(root), "--manifest", str(man), "--out", str(out)]) == 1


@pytest.mark.parametrize("rc", [0, 1])
def test_precheck_new_follows_d57_identity_verdict(tmp_path, rc):
    root, man = _fake_root(tmp_path, b"# dev\n")
    (root / "experiments" / "D57_optionA_dev").mkdir()
    (root / R.IDENT_REL).write_text(
        "import json, sys\n"
        "def main(argv):\n"
        "    a = dict(zip(argv[::2], argv[1::2]))\n"
        f"    open(a['--out'], 'w').write(json.dumps({{'argv': argv}}))\n"
        f"    return {rc}\n")
    out = tmp_path / "o" / "precheck_new.json"
    assert R.main(["precheck", "--role", "new", "--root", str(root), "--manifest", str(man), "--out", str(out)]) == rc
    res = json.loads(out.read_text())
    ident = json.loads(Path(res["identity"]["json"]).read_text())
    assert ident["argv"] == ["--root", str(root), "--manifest", str(man), "--out", res["identity"]["json"]]
    assert res["pass"] is (rc == 0)


def test_precheck_new_without_identity_script_fails(tmp_path):
    root, man = _fake_root(tmp_path, b"# dev\n")
    out = tmp_path / "precheck_new.json"
    assert R.main(["precheck", "--role", "new", "--root", str(root), "--manifest", str(man), "--out", str(out)]) == 1


def test_read_head_windows_gitdir_branch_and_packed_ref(tmp_path):
    common = tmp_path / "c" / "Dev" / "Rubiknetic" / ".git"
    gd = common / "worktrees" / "wt"
    gd.mkdir(parents=True)
    (gd / "HEAD").write_text("ref: refs/heads/g4-optionA-dev\n")
    (gd / "commondir").write_text("../..\n")
    (common / "packed-refs").write_text("# pack-refs\n0a3d9f48aaaa refs/heads/g4-optionA-dev\n")
    root = tmp_path / "wt"
    root.mkdir()
    (root / ".git").write_text("gitdir: C:/Dev/Rubiknetic/.git/worktrees/wt\r\n")
    h = R.read_head(root, drive_root=str(tmp_path))
    assert h == {"head": "ref: refs/heads/g4-optionA-dev", "commit": "0a3d9f48aaaa"}
    (common / "refs" / "heads").mkdir(parents=True)
    (common / "refs" / "heads" / "g4-optionA-dev").write_text("0a3d9f48bbbb\n")     # a loose ref wins
    assert R.read_head(root, drive_root=str(tmp_path))["commit"] == "0a3d9f48bbbb"
