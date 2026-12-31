"""D49: fixes for the D53 worker's findings F-1..F-4 (branch g6-s1-tools, D53 README §6). Nothing is imported from
the D53 branch (merged since 2026-12-20; only the lazy real-start imports of patches 0001 / 0003, checked below); the
G6 block rows below are test fixtures (monkeypatched registry), not a registration."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

import g6_combined as GC
import g6_exec as X
import g6_integrity as GI
import g6_pipeline as P
import g6_rerun as RR
import g6_runner as RN
import seed_audit as SA

TAG = "G6-dev-52000"
OFFSET = 700000


def _rows(tag: str = TAG) -> tuple:
    """The seven rows D53 patch 0004 proposes for 52000-52099 (seed row + six draw-image rows), with a block tag."""
    return (SA.Entry(52000, 52099, "seed", "reserved", "G6 development sub-block (TEST FIXTURE)", "test", tag),) + tuple(
        SA.Entry(752000 + 1000 * r, 752099 + 1000 * r, "draw", "reserved", f"r = {r} images (TEST FIXTURE)", "test",
                 tag) for r in range(6))


def _base() -> tuple:
    """The registry without the rows of the G6 block (applied 2026-12-22 and 2026-12-23 under P-215): the fixture rows stand in for them."""
    return tuple(e for e in SA.REGISTRY if not e.block.startswith(SA.G6_BLOCK_PREFIX))


@pytest.fixture
def registered(monkeypatch):
    monkeypatch.setattr(SA, "REGISTRY", _base() + _rows())


def _trial(seed: int = 52005, r: int = 0, plan_spec: str = "nope.json", scored: bool = True) -> dict:
    rule = P.DrawRule("random_moves", OFFSET, 10)
    draw = rule.draw_seed(seed, r)
    sc = P.make_scramble(rule, draw)
    return {"exp": "g6dev", "tid": f"t{seed}", "seed": seed, "hold": RN.DECLARED_HOLD,
            "scored": scored, "draw_rule": {"kind": "random_moves", "offset": OFFSET, "length": 10, "step": 1000},
            "draw_seed": draw, "r": r, "scramble": {"cubie": sc["cubie"], "moves": sc["moves"]}, "solution": "U",
            "plan_spec": plan_spec, "plan_spec_sha256": "0" * 64, "plan": None, "plan_sha256": None}


def _doc(trials, mode: str = "scored") -> dict:
    return {"mode": mode, "config": {"seed_ranges": [[52000, 52099]], "workers": 1}, "trials": trials}


# ------------------------------------------------------------------------------------- F-1 own-block collisions
def test_f1_own_block_rows_are_not_collisions(registered):
    assert SA.own_block_tags(52005) == {TAG} and SA.own_block_tags(52100) == set()
    assert SA.own_block_tags(None) == set() and SA.own_block_tags(True) == set() and SA.own_block_tags("52005") == set()
    assert P.draw_collisions([752005], trial_seed=52005) == []
    assert P.draw_collisions([755005], trial_seed=52005) == []                     # r = 3 image
    assert P.draw_collisions([752005]) and P.draw_collisions([752005], trial_seed=38000)   # no / other seed: collide
    assert P.draw_collisions([880005], trial_seed=52005)                           # a foreign row still collides


def test_f1_foreign_row_overlapping_the_block_still_collides(monkeypatch):
    foreign = SA.Entry(752000, 752009, "draw", "used", "another lane (TEST FIXTURE)", "test")
    monkeypatch.setattr(SA, "REGISTRY", _base() + _rows() + (foreign,))
    got = P.draw_collisions([752005], trial_seed=52005)
    assert len(got) == 1 and "another lane" in got[0]
    other = _rows("G6-other-block")[1]                                  # a row of a different G6 block
    monkeypatch.setattr(SA, "REGISTRY", tuple(SA.REGISTRY) + (other,))
    assert len(P.draw_collisions([752005], trial_seed=52005)) == 2            # the foreign row and the other block


def test_f1_a_scored_list_over_its_registered_block_is_not_refused_for_collisions(monkeypatch, tmp_path):
    monkeypatch.setattr(SA, "REGISTRY", _base() + _rows())
    v = RN.validate_trials(_doc([_trial(52005), _trial(52006, r=1)]), base=tmp_path)
    assert not [p for p in v["problems"] if "used range" in p], v["problems"]
    assert any("plan spec nope.json missing" in p for p in v["problems"])     # the other checks still run
    monkeypatch.setattr(SA, "REGISTRY", _base() + _rows(""))  # same rows WITHOUT a block tag
    v = RN.validate_trials(_doc([_trial(52005)]), base=tmp_path)
    assert any("used range 752000-752099" in p for p in v["problems"])


def test_f1_seed_audit_check_lists_own_rows_separately(registered, tmp_path):
    root = tmp_path / "empty_root"
    root.mkdir()
    b = SA.Block(52000, 52099, OFFSET, 1000, 5)
    plain = SA.check_block(root, b)
    assert len(plain["registry"]) == 7 and not plain["clean"]                # before the fix: its own rows collide
    own = SA.check_block(root, b, own_block=TAG)
    assert own["registry"] == [] and len(own["own_registry"]) == 7 and own["clean"]
    with pytest.raises(ValueError):
        SA.check_block(root, b, own_block="not-a-g6-tag")


# ------------------------------------------------------------------------------------- F-2 malformed specs
def test_f2_malformed_plan_spec_is_reported_not_raised(tmp_path):
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    t = _trial(52005, plan_spec="bad.json", scored=False)
    rule = P.DrawRule(**t["draw_rule"])
    bad_moves = {"g6": {"schema": P.SPEC_SCHEMA, "draw_rule": t["draw_rule"], "trial_seed": 52007, "r": 0,
                        "draw_seed": rule.draw_seed(52007), "scramble": {**_trial(52007)["scramble"], "moves": "Q2 Z"},
                        "solution": "U"}, "meta": {"moves": "U"}}
    (tmp_path / "bad_moves.json").write_text(json.dumps(bad_moves), encoding="utf-8")
    t2 = _trial(52007, plan_spec="bad_moves.json", scored=False)
    t3 = {**_trial(52009, scored=False), "seed": {"not": "an int"}}
    v = RN.validate_trials(_doc([t, t2, t3], mode="smoke"), base=tmp_path)
    assert not v["ok"] and len(v["trials"]) == 3
    assert any(p.startswith("t52005: malformed") for p in v["problems"]), v["problems"]
    assert any(p.startswith("t52007: malformed") for p in v["problems"]), v["problems"]
    assert any("is not an integer" in p for p in v["problems"])
    with pytest.raises(X.Refusal):
        X.load_g6_trials(_doc([t, t2], mode="smoke"), base=tmp_path)


# ------------------------------------------------------------------------------------- F-3 parent-side code pin
def test_f3_d53_modules_are_pinned_when_present(tmp_path):
    root = tmp_path / "repo"
    for rel in GI.CODE_FILES:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(GI.REPO / rel, root / rel)
    base = GI.code_hashes(root)
    assert set(base) == set(GI.CODE_FILES) == set(GI.pinned_code_files(root))
    rs = root / "experiments" / "D53_g6_s1_tools" / "real_start.py"
    rs.parent.mkdir(parents=True)
    rs.write_text("# stand-in for the D53 parent-side orchestration\n", encoding="utf-8")
    with_rs = GI.code_hashes(root)
    assert set(with_rs) - set(base) == {"experiments/D53_g6_s1_tools/real_start.py"}
    assert GI.pinned_code_files(root)[:len(GI.CODE_FILES)] == GI.CODE_FILES
    diff = sorted(f for f in set(base) | set(with_rs) if base.get(f) != with_rs.get(f))
    assert diff == ["experiments/D53_g6_s1_tools/real_start.py"]          # what the verdict's code check reports


def test_f3_pin_list_is_disjoint_and_nothing_imports_the_d53_lane():
    assert {"experiments/D53_g6_s1_tools/real_start.py", "experiments/D53_g6_s1_tools/d53_common.py"} <= \
        set(GI.PIN_WHEN_PRESENT)
    assert not set(GI.PIN_WHEN_PRESENT) & set(GI.CODE_FILES)
    assert {"src/rubiknetic/g6/seq_tour_adapter.py", "src/rubiknetic/g6/g4_freeze.py"} <= set(GI.CODE_FILES)  # 0002
    assert GI.code_hashes().keys() == set(GI.pinned_code_files())
    # Since the g6-s1-tools merge (D53 patches 0001 / 0003), g6_exec.main and g6_rerun.main import real_start lazily,
    # only on the real-start path after the REAL_EXECUTION_ENABLED refusal; nothing imports the D53 lane at module
    # level, and no other D49 / package file imports it at all.
    lazy = {"g6_exec.py": 1, "g6_rerun.py": 1}
    for f in sorted(Path(X.__file__).parent.glob("*.py")) + sorted((GI.REPO / "src" / "rubiknetic" / "g6").glob("*.py")):
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"^(import|from)\s+(real_start|d53_common|seq_tour_adapter|g4_freeze)\b", text, re.M), f
        hits = re.findall(r"^\s+(?:import|from)\s+(real_start|d53_common|seq_tour_adapter|g4_freeze)\b.*$", text, re.M)
        if f.parent == Path(X.__file__).parent and f.name in lazy:
            assert hits == ["real_start"] * lazy[f.name], (f, hits)
            main = text.split("\ndef main(", 1)[1]
            assert "import real_start as D53RS" in main
            assert main.index("REAL_EXECUTION_ENABLED") < main.index("import real_start as D53RS")
        else:
            assert not hits, (f, hits)


# ------------------------------------------------------------------------------------- F-4 --base and the registry
def test_f4_cli_attempt_registry_is_the_repositorys_whatever_base_is(monkeypatch, tmp_path):
    repo_reg = GI.registry_path(GI.REPO)
    seen = {}

    def fake_verdict(out, trials, base, **kw):
        seen["verdict"] = (base, kw.get("attempt_registry"))
        return {"aggregate": {"status": "REPORTED"}}

    monkeypatch.setattr(X, "run_verdict", fake_verdict)
    assert X.main(["verdict", "--out", str(tmp_path / "run"), "--base", str(tmp_path)]) == 0
    assert seen["verdict"] == (tmp_path, repo_reg)
    other = tmp_path / "elsewhere.jsonl"
    X.main(["verdict", "--out", str(tmp_path / "run"), "--base", str(tmp_path), "--attempt-registry", str(other)])
    assert seen["verdict"] == (tmp_path, other)

    def fake_compare(out, rerun_out, trials, base, **kw):
        seen["compare"] = (base, kw.get("attempt_registry"))
        return {"label": "", "status": "INCOMPLETE", "selection": [], "rerun_integrity": None, "mismatches": [],
                "trials": [], "reattempt": None}

    monkeypatch.setattr(RR, "compare_runs", fake_compare)
    args = ["compare", "--out", str(tmp_path / "run"), "--rerun-out", str(tmp_path / "r10"), "--trials",
            str(tmp_path / "t.json"), "--base", str(tmp_path), "--attempt-registry", str(other)]
    assert RR.main(args) == 1 and seen["compare"] == (tmp_path, other)
    assert RR.main(args[:-2]) == 1 and seen["compare"] == (tmp_path, repo_reg)

    def fake_combined(out, trials, base, **kw):
        seen["combined"] = (base, kw.get("attempt_registry"), kw.get("rerun_attempt_registry"))
        return {"combined_status": "REPORTED"}

    monkeypatch.setattr(GC, "combined_verdict", fake_combined)
    assert GC.main(["--out", str(tmp_path / "run"), "--trials", str(tmp_path / "t.json"), "--base", str(tmp_path)]) == 0
    assert seen["combined"] == (tmp_path, repo_reg, repo_reg)
    assert not (tmp_path / GI.ATTEMPT_REGISTRY).exists()                   # nothing written under --base


def test_f4_s1_plan_part2_commands_carry_base():
    text = (Path(X.__file__).parent / "S1_PILOT_PLAN.md").read_text(encoding="utf-8")
    cmds = re.findall(r"`([^`]*(?:g6_exec\.py (?:smoke|verdict)|g6_combined\.py|\.\.\. run )[^`]*OUT_P2[^`]*)`", text)
    assert len(cmds) >= 5, cmds
    for c in cmds:
        assert "--base OUT_P2" in c, c
