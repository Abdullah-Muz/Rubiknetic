"""D52 item 4: the independent re-scorer (no shared scoring code) and the combined verdict (agreement required)."""
from __future__ import annotations

import ast
import json
import random
from pathlib import Path

import pytest

import d52_testkit as K
from fake_executor import FakeExecutor
from rubiknetic.cube_logic import CubieCube, random_scramble
from rubiknetic.g5_scoring import combined as CB
from rubiknetic.g5_scoring import placeholders as P
from rubiknetic.g5_scoring import rescore as RS
from rubiknetic.g5_scoring import stats as S
from rubiknetic.g5_scoring import verdict as V

SRC = Path(RS.__file__).resolve()
ALLOWED_PROJECT_IMPORTS = {"rubiknetic.cube_logic"}


def imports_of(path: Path) -> set[str]:
    mods = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            mods |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(("." * node.level) + (node.module or ""))
    return mods


def independence_problems(path: Path) -> list[str]:
    bad = []
    for m in imports_of(path):
        if m.startswith(".") or (m.startswith("rubiknetic") and m not in ALLOWED_PROJECT_IMPORTS):
            bad.append(m)
    return bad


def test_rescore_imports_no_scoring_code_with_positive_control(tmp_path):
    assert independence_problems(SRC) == []
    planted = tmp_path / "planted.py"
    planted.write_text(SRC.read_text() + "\nfrom .verdict import classify\nfrom rubiknetic.g5_scoring import stats\n")
    assert sorted(independence_problems(planted)) == [".verdict", "rubiknetic.g5_scoring"]


def test_rescore_constants_equal_the_draft_constants():
    assert RS.CONF == P.CONFIDENCE and RS.H1_MAX_UPPER == P.H1_BOUND_MAX
    assert RS.FACELET_WRONG_MAX == P.WRONG_FACELET_MAX and RS.COMP_TOL == P.BUMP_COMPENSATED_TOL_PX


def test_bisection_statistics_agree_with_scipy():
    for n in (1, 2, 3, 6, 10, 30, 100, 150, 300, 411):
        for k in sorted({0, 1, n // 4, n // 2, (3 * n) // 4, n - 1, n}):
            a, b = S.cp_interval(k, n), RS.clopper_pearson(k, n)
            assert all(abs(x - y) <= 2e-6 for x, y in zip(a, b)), (k, n, a, b)
            assert abs(S.upper_one_sided(k, n) - RS.upper_bound(k, n)) <= 2e-6, (k, n)


def test_own_legality_parser_agrees_with_d27_on_legal_and_illegal_states():
    rng = random.Random(52)
    for s in range(990000, 990150):
        f = RS.state_of_seed(s, 25)
        assert RS.is_legal(f) and V.legal_d27(f)
        c = RS.parse(f)
        assert c == CubieCube().apply_all(random_scramble(25, s))
        g = list(f)
        i, j = rng.sample([k for k in range(54) if k not in RS.CENTRES], 2)
        g[i], g[j] = g[j], g[i]
        g = "".join(g)
        if g != f:
            assert RS.is_legal(g) == V.legal_d27(g)
        tw = list(f)                                  # twist one corner in place: always illegal
        a, b, cc = RS.CORNER_FACELETS[0]
        tw[a], tw[b], tw[cc] = f[b], f[cc], f[a]
        tw = "".join(tw)
        assert not RS.is_legal(tw) and not V.legal_d27(tw)
    assert not RS.is_legal("U" * 54) and not RS.is_legal(None) and not RS.is_legal("?" * 54)


def _script(doc, seed=0):
    rng = random.Random(seed)
    beh = ["identify", "identify_completed", "unknown", "unknown_camera_fault", "wrong_facelet", "raise",
           "fault:rig_az60_el-30", "wrong"]
    s = {}
    for t in doc["trials"]:
        s[t["tid"]] = rng.choice(["bump_flag", "bump_comp", "bump_miss", "unknown"]) if t["cell"] == "bump" else \
            rng.choice(beh)
    return s


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_combined_agrees_on_random_fake_runs(tmp_path, seed):
    doc = K.small_doc()
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor(_script(doc, seed)), doc)
    res = CB.combined_verdict(out, doc, reg, code=K.FIXED_CODE)
    assert res["disagreements"] == [] and res["combined_status"] == "REPORTED"
    assert res["primary"]["cells"].keys() == res["rescore"]["cells"].keys()
    assert res["in_force"] is False and res["uncovered_by_rescore"]


def test_combined_agrees_on_incomplete_and_invalid(tmp_path):
    doc = K.small_doc()
    out, reg = tmp_path / "run", tmp_path / "reg.jsonl"
    K.declare(reg, doc, out)
    from rubiknetic.g5_scoring import runner as R
    with pytest.raises(R.Interrupted):
        K.run(out, doc, FakeExecutor({doc["trials"][5]["tid"]: "oserror"}), reg)
    res = CB.combined_verdict(out, doc, reg, code=K.FIXED_CODE)
    assert res["combined_status"] == "INCOMPLETE" and res["disagreements"] == []
    res = CB.combined_verdict(out, doc, reg, code=K.FIXED_CODE, run_stopped="compute_cap")
    assert res["combined_status"] == "REPORTED" and res["disagreements"] == []
    d2, out2, reg2, _ = K.fresh_run(tmp_path / "b", FakeExecutor({doc["trials"][0]["tid"]: "illegal_known"}))
    res = CB.combined_verdict(out2, d2, reg2, code=K.FIXED_CODE)
    assert res["combined_status"] == "INVALID" and res["rescore_status"] == "INVALID"


def test_primary_invalid_stands_even_if_rescore_reports(tmp_path):
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor())
    (out / "stray.txt").write_text("x")
    res = CB.combined_verdict(out, doc, reg, code=K.FIXED_CODE)
    assert res["primary_status"] == "INVALID" and res["rescore_status"] == "REPORTED"
    assert res["combined_status"] == "INVALID"


@pytest.mark.parametrize("mutate", ["outcome", "count", "interval", "criteria", "stage"])
def test_any_disagreement_requires_a_rerun(tmp_path, mutate):
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor())
    prim = V.verdict(out, doc, reg, code=K.FIXED_CODE)
    prim = json.loads(json.dumps(prim))
    tid = doc["trials"][0]["tid"]
    if mutate == "outcome":
        prim["trials"][tid]["outcome"] = "identified" if prim["trials"][tid]["outcome"] != "identified" else "unknown"
    elif mutate == "count":
        prim["cells"]["bright"]["identified"] += 1
    elif mutate == "interval":
        prim["cells"]["bright"]["identified_ci"][0] += 0.01
    elif mutate == "criteria":
        prim["cells"]["bump"]["criteria"]["bump_rule"] = "PASS" if prim["cells"]["bump"]["criteria"]["bump_rule"] != \
            "PASS" else "FAIL"
    else:
        prim["stage_result"] = "PASS" if prim["stage_result"] != "PASS" else "FAIL"
    res = CB.combined_verdict(out, doc, reg, primary=prim)
    assert res["combined_status"] == "RERUN_REQUIRED" and res["disagreements"]


def test_verdict_cli_exit_codes(tmp_path, capsys):
    import g5_verdict as GV
    doc, out, reg, _ = K.fresh_run(tmp_path, FakeExecutor())
    f = tmp_path / "trials.json"
    f.write_text(json.dumps(doc))
    base = ["--trials", str(f), "--out", str(out), "--registry", str(reg)]
    assert GV.main(["primary", *base], code=K.FIXED_CODE) == 0
    assert GV.main(["rescore", "--out", str(out)]) == 0
    assert GV.main(["combined", *base, "--json", str(tmp_path / "v.json")], code=K.FIXED_CODE) == 0
    assert json.loads((tmp_path / "v.json").read_text())["combined_status"] == "REPORTED"
    assert GV.main(["combined", *base, "--json", str(out / "v.json")], code=K.FIXED_CODE) == 2
    assert GV.main(["primary", *base], code={"x": "y"}) == 4
    capsys.readouterr()
