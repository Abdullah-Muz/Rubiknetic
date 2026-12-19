"""Tests of tools/sim_import_graph.py (static import graph of the G4 simulation-time code). No MuJoCo, no simulation:
the tool parses source files only. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf tools/test_sim_import_graph.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import ast  # noqa: E402
import importlib.util  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
_spec = importlib.util.spec_from_file_location("sim_import_graph", HERE / "sim_import_graph.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)


def _frozen_scan_module():
    """tests/test_scored_g4_runner.py (frozen) loaded from source, for its static_closure and reviewed sites."""
    spec = importlib.util.spec_from_file_location("_frozen_g4_runner_tests", REPO / "tests" / "test_scored_g4_runner.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_tool_is_stdlib_only():
    code = ("import sys, importlib.util as u; s = u.spec_from_file_location('x', 'tools/sim_import_graph.py'); "
            "m = u.module_from_spec(s); s.loader.exec_module(m); m.audit(); "
            "print(sorted(k for k in ('numpy', 'mujoco', 'scipy') if k in sys.modules))")
    r = subprocess.run([sys.executable, "-B", "-c", code], cwd=REPO, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "[]"


def test_scan_agrees_with_the_frozen_g4_coverage_scan():
    """Same rules as the frozen scan: the reviewed sites are a copy, and both give the same closure from seq_tour.py
    (the frozen scan is uncached and slow on /mnt/c, so it runs once)."""
    F = _frozen_scan_module()
    assert S.REVIEWED_LOADER_SITES == F.REVIEWED_LOADER_SITES
    assert S.LOADER_CALLS == F.LOADER_CALLS
    mine, p1, s1 = S.static_closure([S.CONTROLLER_ROOT], REPO)
    theirs, p2, s2 = F.static_closure([S.CONTROLLER_ROOT], REPO)
    assert mine == theirs, mine ^ theirs
    assert s1 == s2 and not p1 and not p2


def test_audit_on_the_repository():
    r = S.audit(REPO)
    assert not r["problems"], r["problems"]
    assert r["not_frozen_reachable"] == []                       # every worker-side file is frozen
    assert r["worker_only"] == ["experiments/E9_scored_g4/run.py"]   # the harness is the only non-controller file
    cls = r["frozen_classes"]
    assert set(cls) == set(S.frozen_paths(REPO))
    assert "unclassified" not in cls.values(), [p for p, c in cls.items() if c == "unclassified"]
    for p in ("experiments/D28_g4_planner/seq_tour.py", "experiments/D17_real_holder_m7/hold.py",
              "experiments/D17_real_holder_m7/turn.py", "experiments/E7_scored_m7/run.py",
              "experiments/G3_env/residual/g3_magnets.py", "src/rubiknetic/cube_physics", "src/rubiknetic/cube_logic",
              "experiments/D26_handoff_pilot/tour.py"):
        assert cls[p] == S.CLASS_CONTROLLER, p
    assert cls["experiments/E9_scored_g4/run.py"] == S.CLASS_RUNNER
    assert cls["experiments/E9_scored_g4/scored_list.py"] == S.CLASS_SCORING    # parent-side only
    assert cls["experiments/D28_g4_planner/compile.py"] == S.CLASS_COMPILER
    assert cls["tests/test_g4_verdict.py"] == S.CLASS_TESTS_DOCS
    # explicit role lists hold frozen, unreachable paths only
    for p in S.COMPILER_PATHS + S.SCORING_PATHS:
        assert p in cls and cls[p] in (S.CLASS_COMPILER, S.CLASS_SCORING), p
    assert r["proposed_controller_list"] == [p for p in S.frozen_paths(REPO) if cls[p] == S.CLASS_CONTROLLER]


# Freeze-edit proposal Appendix C (docs/G4_FREEZE_EDITS_PROPOSAL.md on g4-postpilot-prep, R-30 A) adds these to the
# G4 FROZEN_PATHS; rehearsal finding F1 (docs/G4_FREEZE_REHEARSAL_2026-12-19.md): they were unclassified.
APPENDIX_C_FROZEN = ("experiments/E9_scored_g4/pilot_r2/check_plans.py",
                     "experiments/E9_scored_g4/pilot_r2/make_trials.py",
                     "tests/test_g4_check_plans.py")


def test_audit_with_appendix_c_frozen_paths(monkeypatch):
    """The audit on the repository with Appendix C's three frozen paths added to a fake FROZEN list: every path is
    classified, the two plan-gate files as compiler paths (the gate runs on compiled plans, as plan_provenance.py),
    and the controller list is unchanged (neither file is reachable from the worker)."""
    real = S.frozen_paths(REPO)
    fake = real + [p for p in APPENDIX_C_FROZEN if p not in real]
    monkeypatch.setattr(S, "frozen_paths", lambda repo: list(fake))
    r = S.audit(REPO)
    cls = r["frozen_classes"]
    assert set(cls) == set(fake)
    assert "unclassified" not in cls.values(), [p for p, c in cls.items() if c == "unclassified"]
    assert cls["experiments/E9_scored_g4/pilot_r2/check_plans.py"] == S.CLASS_COMPILER
    assert cls["experiments/E9_scored_g4/pilot_r2/make_trials.py"] == S.CLASS_COMPILER
    assert cls["tests/test_g4_check_plans.py"] == S.CLASS_TESTS_DOCS
    assert set(r["proposed_controller_list"]) == set(S.controller_paths(REPO))
    assert set(S.PENDING_COMPILER_PATHS) <= set(APPENDIX_C_FROZEN)       # the pending list is Appendix C's, no more
    for p in S.PENDING_COMPILER_PATHS:                                  # pending paths exist and are not reachable
        assert (REPO / p).is_file(), p
        assert p not in r["worker_closure"], p


def test_worker_side_scoping():
    src = ("from pathlib import Path\nHERE = Path(__file__).resolve().parent\nA = HERE / 'a.py'\nB = HERE / 'b.py'\n"
           "C = B\ndef used():\n    return C\ndef unused():\n    return A\ndef run_job():\n    return used()\n")
    tree = S.worker_side(ast.parse(src), ("run_job",))
    kept = ast.unparse(tree)
    assert "def run_job" in kept and "def used" in kept and "def unused" not in kept
    assert "HERE = " in kept and "B = " in kept and "C = " in kept and "A = " not in kept


def test_static_closure_on_a_synthetic_tree(tmp_path):
    def w(rel, s):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(s, encoding="utf-8")
    w("a/main.py", "import sys\nfrom pathlib import Path\nHERE = Path(__file__).resolve().parent\n"
                   "sys.path.insert(0, str(HERE.parent / 'b'))\nimport helper\n"
                   "def f():\n    import importlib.util as u\n    u.spec_from_file_location('x', HERE.parent / 'c' / 'l.py')\n")
    w("b/helper.py", "X = 1\n")
    w("c/l.py", "import os\n")
    w("d/unrelated.py", "Y = 2\n")
    w("src/pkg/__init__.py", "")
    S._LISTING.clear()
    closure, problems, _ = S.static_closure(["a/main.py"], tmp_path)
    assert closure == {"a/main.py", "b/helper.py", "c/l.py"} and not problems
    w("a/main.py", "import sys, os\nsys.path.insert(0, os.environ['X'])\nexec(open(os.environ['Y']).read())\n")
    closure, problems, sites = S.static_closure(["a/main.py"], tmp_path, reviewed={})
    assert any("sys.path entry not evaluable" in p for p in problems)
    assert any("unreviewed loader call" in p for p in problems) and sites == {("a/main.py", "<module>")}


def test_classify_frozen_rules():
    frozen = ["x/ctrl.py", "x/dir", "x/run.py", "experiments/D28_g4_planner/compile.py",
              "experiments/E9_scored_g4/verdict.py", "tests/t.py", "doc.md", "x/new.py",
              "experiments/D26_handoff_pilot/tour.py"]
    c = S.classify_frozen(frozen, {"x/ctrl.py", "x/dir/m.py"}, {"x/ctrl.py", "x/dir/m.py", "x/run.py"})
    assert c == {"x/ctrl.py": "controller", "x/dir": "controller", "x/run.py": "runner",
                 "experiments/D28_g4_planner/compile.py": "compiler", "experiments/E9_scored_g4/verdict.py": "scoring",
                 "tests/t.py": "tests-docs", "doc.md": "tests-docs", "x/new.py": "unclassified",
                 "experiments/D26_handoff_pilot/tour.py": "controller"}


def test_every_reachable_frozen_file_is_a_controller_path():
    """The completeness rule (2026-12-19): every G4 frozen file that the simulation worker can load from seq_tour.py
    is on tools/post_pilot_check.py CONTROLLER_PATHS (the zero-diff list of runbook step 7 and of the D-3 option-B
    check). Fails when a frozen controller module is added or a new import reaches one that is not listed."""
    r = S.audit(REPO)
    assert not r["problems"], r["problems"]
    assert r["missing_from_controller_list"] == [], r["missing_from_controller_list"]
    ctrl = S.controller_paths(REPO)
    frozen = S.frozen_paths(REPO)
    assert all(c in frozen for c in ctrl), [c for c in ctrl if c not in frozen]      # entries are frozen paths
    assert r["controller_entries_not_reachable"] == []         # nothing listed that the worker cannot load (tour.py
    assert set(ctrl) == set(r["proposed_controller_list"])     # is the one named exception, NAMED_CONTROLLER)
    assert len(ctrl) == len(set(ctrl)) == 41
    assert S.RUN_PY not in ctrl                                 # the harness is not a controller path (O-9)
