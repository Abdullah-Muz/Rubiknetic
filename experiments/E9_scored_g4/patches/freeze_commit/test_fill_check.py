"""Tests of fill_check.py on synthetic repositories (no MuJoCo, no real tree read)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("fill_check", Path(__file__).with_name("fill_check.py"))
FC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FC)


def _repo(tmp_path, run_extra="", frozen=("a.py", "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md")):
    r = tmp_path / "repo"
    (r / "experiments/E9_scored_g4").mkdir(parents=True)
    (r / FC.RUNNER).write_text("FROZEN = True\nFROZEN_PATHS = [\n" + "".join(f"    {p!r},\n" for p in frozen)
                               + "]\n" + run_extra, encoding="utf-8")
    return r


def test_clean_tree_exits_0(tmp_path, capsys):
    r = _repo(tmp_path)
    (r / "a.py").write_text("x = 1\n")
    (r / "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md").write_text("text ⟦OPEN: N-R3-7 result⟧\n",
                                                                         encoding="utf-8")
    assert FC.main(["--repo", str(r)]) == 0


def test_each_marker_is_listed_with_its_line(tmp_path, capsys):
    r = _repo(tmp_path)
    (r / "a.py").write_text("x = 1  # ⟦FILL: DECISION_LOG row⟧\ny = 2\nz = 3  # ⟦PILOT:key⟧\n", encoding="utf-8")
    (r / "experiments/E9_scored_g4/seed_search_ack.json").write_text('[{"source": "by FILL: DECISION_LOG row"}]\n',
                                                                    encoding="utf-8")
    assert FC.main(["--repo", str(r)]) == 1
    out = capsys.readouterr().out.splitlines()
    assert [x.split(": ")[0] for x in out] == ["a.py:1", "a.py:3", "experiments/E9_scored_g4/seed_search_ack.json:1"]


def test_unlisted_file_is_not_read_and_missing_runner_is_refused(tmp_path):
    r = _repo(tmp_path)
    (r / "other.py").write_text("# ⟦FILL⟧\n", encoding="utf-8")
    assert FC.main(["--repo", str(r)]) == 0
    assert FC.main(["--repo", str(tmp_path / "nowhere")]) == 2
