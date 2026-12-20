"""D57 flag-OFF identity: the real seq_tour.py passes; each way an insertion could change the OFF path is caught."""
from __future__ import annotations

import ast
import inspect
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import flag_off_identity as FI  # noqa: E402
import opta_hooks as OH  # noqa: E402
from test_d57_hooks import forbidden, names  # noqa: E402

SEQ = REPO / FI.SEQ_REL

BASE = '''X = 1


def run(a):
    b = a + 1
    c = b * 2
    return c
'''


def blob(s: str) -> str:
    return FI.git_blob_id(s.encode("utf-8"))


def with_lines(after: str, extra: str, src: str = BASE) -> str:
    i = src.index(after) + len(after)
    return src[:i] + extra + src[i:]


GOOD = with_lines("X = 1\n", "OPTA = None\n")
GOOD = with_lines("    b = a + 1\n", "    if OPTA is not None:            # hook\n        b = OPTA.f(b)\n", GOOD)


def test_real_seq_tour_passes():
    res = FI.check_source(SEQ.read_text(encoding="utf-8"))
    assert res["pass"], res["problems"]
    assert res["rebuilt_blob"] == FI.BASE_BLOB and res["n_guards"] == 9
    hooks = sorted(h for g in res["guards"] for h in g["hooks"])
    assert hooks == sorted(["describe", "b_after_p1", "b_before_h2", "b_after_h2", "a_r1_orientation", "a_after_r1",
                            "a_after_r2", "pre_turn"])
    assert b"\r\n" not in SEQ.read_bytes()


def test_blob_table_unchanged():
    res = FI.check_table(REPO)
    assert res["pass"] and res["files"] == 448, res["differ"][:5]


def test_synthetic_good_insertion_passes():
    assert FI.check_source(GOOD, blob(BASE))["pass"]


@pytest.mark.parametrize("src, msg", [
    (with_lines("        b = OPTA.f(b)\n", "    else:\n        b = 0\n", GOOD), "else"),
    (with_lines("    c = b * 2\n", "    d = OPTA\n", GOOD), "outside a guard"),
    (GOOD.replace("b = OPTA.f(b)", "z = OPTA.f(b)"), "new local"),
    (GOOD.replace("b = OPTA.f(b)", "yield OPTA.f(b)"), "Yield"),
    (GOOD.replace("OPTA = None\n", "OPTA = 0\n"), "exactly once"),
    (with_lines("    c = b * 2\n", "    c = c + 0\n", GOOD), "blob"),
    (GOOD.replace("    b = a + 1\n    if", "    b = a + 1; q = 1\n    if"), "blob"),
    (with_lines("X = 1\n", "if OPTA is not None:\n    X = 2\n", GOOD), "module level"),
    (GOOD.replace("        b = OPTA.f(b)\n", "        global OPTA\n        b = OPTA.f(b)\n"), "global"),
])
def test_synthetic_violations_caught(src, msg):
    res = FI.check_source(src, blob(BASE))
    assert not res["pass"] and any(msg in p for p in res["problems"]), res["problems"]


def _guards(tree):
    return [n for n in ast.walk(tree) if FI.is_guard(n)]


def test_guard_bodies_name_no_cube_state_and_hook_calls_match_signatures():
    tree = ast.parse(SEQ.read_text(encoding="utf-8"))
    F = forbidden()
    for g in _guards(tree):
        assert not names(g) & F, (g.lineno, names(g) & F)
        for c in ast.walk(g):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and getattr(c.func.value, "id", "") == "OPTA":
                sig = inspect.signature(getattr(OH.Hooks, c.func.attr))
                params = list(sig.parameters)[1:]
                bound = sig.bind(None, *[None] * len(c.args), **{k.arg: None for k in c.keywords})
                assert bound and set(k.arg for k in c.keywords) <= set(params), (c.func.attr, params)


def test_opta_default_none_and_never_set_by_scored_or_main_paths():
    tree = ast.parse(SEQ.read_text(encoding="utf-8"))
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for name in ("scored_tour", "main", "reset_phase", "simulation_started", "split_arrays", "write_outputs"):
        assert "OPTA" not in names(fns[name]), name
    runner = (REPO / "experiments" / "E9_scored_g4" / "run.py").read_text(encoding="utf-8")
    assert "OPTA" not in runner and "opta_hooks" not in runner and "seq_tour_dev" not in runner


def test_no_scored_or_test_file_names_the_dev_modules():
    hits = []
    for base in ("src", "experiments/E9_scored_g4", "tests"):
        for p in (REPO / base).rglob("*.py"):
            t = p.read_text(encoding="utf-8", errors="replace")
            if "opta_hooks" in t or "seq_tour_dev" in t or "D57_optionA_dev" in t:
                hits.append(str(p))
    assert not hits


# ---- revision 1 (m12): artifact check against a pilot manifest -------------------------------------------------------
def test_manifest_artifact_check(tmp_path):
    import hashlib
    import json
    root = tmp_path / "wt"
    arts = {"third_party_cad/robot/generated/m.xml": b"model", "experiments/D8_alignment/results/tables/t.npz": b"tbl"}
    for rel, data in arts.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)
    man = {"commit": "abc", "artifacts": {rel: hashlib.sha256(d).hexdigest() for rel, d in arts.items()}}
    man["artifacts"]["experiments/D28_g4_planner/seq_tour.py"] = "0" * 64           # .py: not an artifact here
    man["artifacts"]["experiments/D28_g4_planner/results/compiled/pilot_r2/seq_1.json"] = "0" * 64   # plan
    mf = tmp_path / "MANIFEST.json"
    mf.write_text(json.dumps(man), encoding="utf-8")
    r = FI.check_artifacts(root, mf)
    assert r["pass"] and r["checked"] == 2
    (root / "experiments/D8_alignment/results/tables/t.npz").write_bytes(b"drifted")
    r = FI.check_artifacts(root, mf)
    assert not r["pass"] and r["differ"] == [{"file": "experiments/D8_alignment/results/tables/t.npz",
                                              "why": "sha256 differs"}]
    (root / "third_party_cad/robot/generated/m.xml").unlink()
    assert {"file": "third_party_cad/robot/generated/m.xml", "why": "missing"} in FI.check_artifacts(root, mf)["differ"]


def test_docstring_no_longer_claims_unchanged_name_resolution():
    """m1: the static proof's wording."""
    assert "name resolution is unchanged" not in FI.__doc__ and "cell variable" in FI.__doc__
