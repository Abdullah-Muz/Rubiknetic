"""Tests of fill_scored_trials.py (G3) with synthetic plans and the fake block 990000-990999 (draws 1490000+), outside
every registered range. No MuJoCo, no compile, no simulation; no real seed list, plan or trial list is read or written.

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 PYTHONPATH=src ~/.venvs/rubiknetic/bin/python -B -m pytest -q -rA \
      -p no:cacheprovider experiments/E9_scored_g4/test_fill_scored_trials.py
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fill_scored_trials as F  # noqa: E402
import run as R  # noqa: E402
import scored_list as SL  # noqa: E402

RULES = F.fake_block_rules()
COMMIT = "0123456789abcdef0123456789abcdef01234567"
TAG, NOTE = "k8-x568-sg10", "test scored compile"
# a typical gated plan's op kinds: first turn at 5, then b_receive 6 and turn 9 (eligible for every fault)
KINDS = ["b_receive", "a_receive", "carry", "b_receive", "a_receive", "turn", "b_receive", "a_receive", "carry",
         "turn", "carry", "b_receive", "a_receive", "turn"]
ONE_TURN = KINDS[:9] + ["carry"]                       # no turn after the first turn: TF3/TF4 ineligible


def _plan(draw: int, kinds=KINDS, fail=None) -> dict:
    ops = [{"op": k, "pad_axis": "x", "A_gid": "COAX-p97:n-x:y+y", "B_gid": "g", "nomA": None, "plan": {}}
           for k in kinds]
    return {"meta": {"moves": R.scramble_string(draw), "allowed": TAG, "seed": draw, "note": NOTE},
            "plan_cost": [0, 0], "steps": [], "unrun_edges": [], "ops": ops, "fail": fail, "search": {},
            "carry_stand_gate_mm": 10.0}


def _skeleton() -> dict:
    return SL.skeleton(RULES)


def _setup(tmp_path: Path, special: dict | None = None, extra_draws=(), omit=()):
    """repo with plans for every r = 0 draw (+ extra_draws); special {draw: 'graph' | 'fail' | 'harness' | kinds}."""
    repo = tmp_path / "repo"
    plans = repo / "plans"
    plans.mkdir(parents=True)
    special = special or {}
    draws = [t["draw_seed"] for t in _skeleton()["trials"]] + list(extra_draws)
    draws = [d for d in draws if d not in omit]
    recs = []
    for j, d in enumerate(draws):
        sp = special.get(d)
        moves = R.scramble_string(d)
        if sp == "graph":
            recs.append({"j": j, "moves": moves, "fail": {"kind": "graph"}, "s": 0.1})
            continue
        if sp == "harness":
            recs.append({"j": j, "moves": moves, "fail": {"kind": "harness", "why": "boom"}, "s": 0.1})
            continue
        fail = {"kind": "continuity", "op": 3} if sp == "fail" else None
        p = _plan(d, kinds=sp if isinstance(sp, list) else KINDS, fail=fail)
        (plans / f"seq_{d}.json").write_text(json.dumps(p, default=float), encoding="utf-8")
        recs.append({"j": j, "moves": moves, "fail": fail, "cost": [1, 2], "n_ops": len(p["ops"]), "s": 1.0})
    summ = {"meta": {"n": len(draws), "length": 6, "k": 8, "seeds": draws, "exclude_ranks": [5, 6, 8],
                     "allowed_tag": TAG, "workers": 3, "note": NOTE}, "compiled_ok": 0, "records": recs}
    return repo, plans, summ


def _build(repo, plans, summs, **kw):
    return F.build(kw.pop("seed_list", _skeleton()), plans, summs, kw.pop("commit", COMMIT), kw.pop("mem", 2.0), repo,
                   kw.pop("rules", RULES))


def test_fake_block_rules_mirror_the_registered_rules():
    reg = SL.current_rules()
    assert RULES["seed_range"] == (990000, 990999) and RULES["blocks"] == reg["blocks"]
    assert RULES["hold_by_seed_parity"] == reg["hold_by_seed_parity"] == {"even": "c1", "odd": "c1"}   # P-211 (a)
    assert RULES["n_clean"] == reg["n_clean"] and RULES["n_fault_per_tf"] == reg["n_fault_per_tf"]
    assert RULES["compile_provenance"] == reg["compile_provenance"]
    assert all(F.TEST_SEED_BLOCK[0] <= s <= F.TEST_SEED_BLOCK[1] for s in RULES["rerun_seeds"])
    assert not (set(range(*reg["seed_range"])) & set(range(*RULES["seed_range"])))


def test_clean_fill_passes_load_trials_and_the_rules(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    doc, rep = _build(repo, plans, [summ])
    R.load_trials(copy.deepcopy(doc), plan_root=repo)
    assert SL.list_problems(doc, repo, RULES) == []
    assert list(doc) == ["mode", "config", "skipped_draws", "trials", "selfcheck_rerun", "compile_provenance"]
    assert len(doc["trials"]) == 30 and doc["skipped_draws"] == [] and rep["d6_fraction"] == 0.0
    for t in doc["trials"]:
        assert list(t) == list(R.TRIAL_FIELDS)
        assert t["hold"] == "c1"                                   # R4: c1 for every seed (P-211 (a))
        assert t["draw_seed"] == t["seed"] + 500000 and t["r"] == 0
        assert t["sequence"] == R.scramble_string(t["draw_seed"]) and t["plan"] == f"plans/seq_{t['draw_seed']}.json"
        assert t["fault_op"] == {None: None, "TF1": 6, "TF2": 6, "TF5": 6, "TF3": 9, "TF4": 9}[t["fault"]]
    assert doc["config"]["seed_ranges"] == [[990000, 990999]] and doc["config"]["min_free_mem_gb"] == 2.0
    assert doc["selfcheck_rerun"] == ["G4-1/s990000", "G4-1/s990001"]
    e = doc["compile_provenance"]["G4-6/s990509"]
    assert e["compiler_commit"] == COMMIT and e["args"] == dict(SL.COMPILE_ARGS, allowed_tag=TAG, note=NOTE)


def test_holds_and_blocks_are_copied_from_the_skeleton_not_assigned(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    doc, _ = _build(repo, plans, [summ])
    sk = _skeleton()
    assert [(t["exp"], t["tid"], t["seed"], t["hold"], t["fault"]) for t in doc["trials"]] == \
        [(t["exp"], t["tid"], t["seed"], t["hold"], t["fault"]) for t in sk["trials"]]


@pytest.mark.parametrize("seed,kind", [(990003, "graph"), (990504, "one_turn")])
def test_skips_are_listed_with_provenance_and_evidence(tmp_path, seed, kind):
    """One skip (1 of 31 draws, under D6's 5 %): G4-1 not plannable at r = 0, or G4-4 (TF3) without a turn after its
    first turn (no_eligible_fault_op)."""
    d = {t["seed"]: t for t in _skeleton()["trials"]}[seed]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, {d: "graph" if kind == "graph" else ONE_TURN}, extra_draws=[d + 1000])
    doc, rep = _build(repo, plans, [summ])
    assert SL.list_problems(doc, repo, RULES) == []
    [s] = doc["skipped_draws"]
    assert (s["seed"], s["r"], s["draw_seed"]) == (seed, 0, d)
    assert s["compile"] == doc["compile_provenance"][f"{'G4-1' if seed < 990500 else 'G4-4'}/s{seed}"]
    if kind == "graph":
        assert s["reason"] == "not_plannable" and s["evidence"] == {"result": "not_plannable"}
    else:
        ev = s["evidence"]
        assert s["reason"] == "no_eligible_fault_op" and ev["fault"] == "TF3" and ev["op_kinds"] == ONE_TURN
        assert len(ev["plan_sha256"]) == 64
    t = next(t for t in doc["trials"] if t["seed"] == seed)
    assert (t["r"], t["draw_seed"], t["plan"]) == (1, d + 1000, f"plans/seq_{d + 1000}.json")
    assert rep["n_draws"] == 31 and rep["d6"]["d6_total"] == 1


def test_d6_stop_rule_two_skips_of_32_refuse_one_of_31_passes(tmp_path):
    sk = {t["seed"]: t for t in _skeleton()["trials"]}
    d1, d2 = sk[990005]["draw_seed"], sk[990007]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, {d1: "fail", d2: "graph"}, extra_draws=[d1 + 1000, d2 + 1000])
    with pytest.raises(R.Refusal, match="R8"):
        _build(repo, plans, [summ])
    repo2, plans2, summ2 = _setup(tmp_path / "b", {d1: "fail"}, extra_draws=[d1 + 1000])
    doc, rep = _build(repo2, plans2, [summ2])
    s = doc["skipped_draws"][0]
    assert s["reason"] == "compile_failure" and s["evidence"]["fail"] == {"kind": "continuity", "op": 3}
    assert len(s["evidence"]["plan_sha256"]) == 64 and rep["d6_fraction"] == round(1 / 31, 4)


def test_missing_replacement_draw_names_what_to_compile(tmp_path):
    sk = {t["seed"]: t for t in _skeleton()["trials"]}
    d = sk[990010]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, {d: "graph"})
    with pytest.raises(F.NeedCompile) as ei:
        _build(repo, plans, [summ])
    assert ei.value.draws == [d + 1000]
    # a second summary with the replacement completes the fill
    repo2 = repo
    p = _plan(d + 1000)
    (plans / f"seq_{d + 1000}.json").write_text(json.dumps(p), encoding="utf-8")
    s2 = {"meta": dict(summ["meta"], seeds=[d + 1000], n=1),
          "records": [{"j": 0, "moves": R.scramble_string(d + 1000), "fail": None, "cost": [1], "s": 1.0}]}
    doc, rep = _build(repo2, plans, [summ, s2])
    assert next(t for t in doc["trials"] if t["seed"] == 990010)["r"] == 1 and rep["n_skipped"] == 1


@pytest.mark.parametrize("mutate,match", [
    (lambda s, p: s["meta"].update(exclude_ranks=[5, 6]), "registered"),
    (lambda s, p: s["meta"].update(note=None), "non-empty"),
    (lambda s, p: s["meta"].pop("seeds"), "meta.seeds"),
])
def test_refuses_bad_summaries(tmp_path, mutate, match):
    repo, plans, summ = _setup(tmp_path)
    mutate(summ, plans)
    with pytest.raises(F.Stop, match=match):
        _build(repo, plans, [summ])


def test_refuses_two_summaries_with_different_tags(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    s2 = copy.deepcopy(summ)
    s2["meta"]["allowed_tag"] = "k8-x568"
    with pytest.raises(F.Stop, match="share one"):
        _build(repo, plans, [summ, s2])


def test_refuses_harness_failures_and_inconsistent_plans(tmp_path):
    d = _skeleton()["trials"][0]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, {d: "harness"})
    with pytest.raises(F.Stop, match="harness"):
        _build(repo, plans, [summ])
    repo, plans, summ = _setup(tmp_path / "b")
    bad = _plan(d)
    bad["meta"]["moves"] = "U U U U U U"
    (plans / f"seq_{d}.json").write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(F.Stop, match="random_scramble"):
        _build(repo, plans, [summ])
    bad = _plan(d)
    bad["carry_stand_gate_mm"] = 5.0
    (plans / f"seq_{d}.json").write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(F.Stop, match="carry_stand_gate_mm"):
        _build(repo, plans, [summ])
    (plans / f"seq_{d}.json").unlink()
    with pytest.raises(F.Stop, match="missing"):
        _build(repo, plans, [summ])


def test_refuses_a_changed_or_prefilled_seed_list(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    for mut, match in ((lambda s: s["trials"][0].update(hold="straddle"), "fixed fields"),
                       (lambda s: s["trials"][3].update(seed=990004), "fixed fields"),
                       (lambda s: s["trials"].pop(), "trials"),
                       (lambda s: s["trials"][0].update(plan="x.json"), "already filled"),
                       (lambda s: s.update(selfcheck_rerun=["G4-1/s990002"]), "selfcheck_rerun"),
                       (lambda s: s["config"].update(workers=2), "config")):
        sl = _skeleton()
        mut(sl)
        with pytest.raises(F.Stop, match=match):
            _build(repo, plans, [summ], seed_list=sl)


def test_fake_seeds_are_refused_outside_test_mode_and_real_seeds_inside(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    with pytest.raises(F.Stop):
        F.build(_skeleton(), plans, [summ], COMMIT, 2.0, repo, None)          # production rules: 33000-33999
    with pytest.raises(F.Stop, match="test-block seeds"):
        F.check_seed_list(_skeleton(), SL.current_rules(), test=False)
    with pytest.raises(F.Stop, match="fake block"):
        F.check_seed_list(SL.skeleton(), SL.current_rules(), test=True)       # the real skeleton in test mode


def test_memory_value_and_commit_checks(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    for mem in (1.5, 2.2, "2"):
        with pytest.raises(F.Stop, match="min_free_mem_gb"):
            _build(repo, plans, [summ], mem=mem)
    reg = SL.SKELETON_CONFIG.get("min_free_mem_gb")
    if reg is not None:                                 # g4-freeze-prep: 2.0 registered; another value is refused
        with pytest.raises(F.Stop, match="SKELETON_CONFIG"):
            _build(repo, plans, [summ], mem=reg + 0.5)
    else:                                               # main: undecided in the skeleton; the given value is used
        doc, _ = _build(repo, plans, [summ], mem=2.5)
        assert doc["config"]["min_free_mem_gb"] == 2.5
    with pytest.raises(F.Stop, match="40-hex"):
        _build(repo, plans, [summ], commit="abc")


def test_cli_test_mode_writes_new_file_only_outside_the_repo(tmp_path, capsys):
    repo, plans, summ = _setup(tmp_path)
    sl = tmp_path / "skeleton.json"
    sl.write_text(json.dumps(_skeleton()), encoding="utf-8")
    sp = tmp_path / "summary.json"
    sp.write_text(json.dumps(summ), encoding="utf-8")
    out = tmp_path / "out" / "scored_trials_test.json"
    out.parent.mkdir()
    base = ["--seed-list", str(sl), "--plans", str(plans), "--summary-json", str(sp), "--compiler-commit", COMMIT,
            "--min-free-mem-gb", "2.0"]
    assert F.main(base + ["--out", str(out), "--test-block", "--repo", str(repo)]) == 0
    assert "TEST MODE" in capsys.readouterr().out
    doc = json.loads(out.read_text())
    R.load_trials(doc, plan_root=repo)
    assert F.main(base + ["--out", str(out), "--test-block", "--repo", str(repo)]) == 1      # never overwritten
    assert F.main(base + ["--out", str(tmp_path / "o2.json"), "--repo", str(repo)]) == 1     # --repo needs test mode
    assert F.main(base + ["--out", str(tmp_path / "o3.json")]) == 1                          # fake seeds, real rules
    assert F.main(base + ["--out", str(R.SCORED_TRIALS_FILE)]) == 1                         # registered frozen path
    assert F.main(base + ["--out", str(HERE / "fill_test_never.json"), "--test-block", "--repo", str(repo)]) == 1
    assert not (HERE / "fill_test_never.json").exists() and not R.SCORED_TRIALS_FILE.exists()
    err = capsys.readouterr().err
    assert "registered frozen path" in err and "test mode never writes inside the repository" in err


def test_cli_need_compile_exit_3(tmp_path, capsys):
    d = _skeleton()["trials"][4]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, omit=[d])
    sl = tmp_path / "skeleton.json"
    sl.write_text(json.dumps(_skeleton()), encoding="utf-8")
    sp = tmp_path / "summary.json"
    sp.write_text(json.dumps(summ), encoding="utf-8")
    rc = F.main(["--seed-list", str(sl), "--plans", str(plans), "--summary-json", str(sp), "--compiler-commit", COMMIT,
                 "--min-free-mem-gb", "2.0", "--out", str(tmp_path / "o.json"), "--test-block", "--repo", str(repo)])
    assert rc == 3 and f"--seeds {d}" in capsys.readouterr().err and not (tmp_path / "o.json").exists()


def test_dry_run_branch_returns_before_any_simulation():
    """FACT check for the docstring: in run.py _main the --dry-run branch returns before execute() and before any git,
    memory or disk check; the scored path refuses earlier while FROZEN is False."""
    src = (HERE / "run.py").read_text(encoding="utf-8")
    body = src[src.index("def _main(a)"):]
    i_dry, i_exec = body.index("if a.dry_run:"), body.index("n = execute(")
    i_frozen = body.index("if not smoke and not FROZEN:")
    assert i_frozen < i_dry < i_exec
    dry = body[i_dry:body.index("out = a.smoke_dir")]
    assert "return" in dry and "execute" not in dry and "_git" not in dry


def test_no_mujoco_loaded():
    assert "mujoco" not in sys.modules


@pytest.mark.parametrize("d", ["pilot_d10", "pilot_r2", "pilot_r3", "fault_smoke_d3"])
def test_out_inside_a_pilot_folder_is_refused_before_any_write(d):
    """scored_c1 readiness (2026-12-22): PROTECTED_DIRS lacked pilot_r3 (round 3, P-212); the check only resolves the
    path, it writes nothing."""
    out = F.HERE / d / "sc1_never_written.json"
    with pytest.raises(F.Stop, match="refusing to write into"):
        F._guard_out(out, test=False)
    assert not out.exists()
