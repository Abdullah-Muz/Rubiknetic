"""D53 T-4: the dev-seed trial-list builder on the D49 FIXTURE plans (D10 six-move plans seen as solves of their
inverse; compiled by nobody: the committed D10 compile output). No MuJoCo, no compile, no simulation. The real
Part-2 specs and plans do not exist; the dev-block seed check is tested on its own."""
from __future__ import annotations

import json
import shutil

import pytest

import d53_common as C
import g6_exec as X
import g6_fake_executor as F
import g6_integrity as GI
import g6_runner as RN
import s1_trial_list as TL
import seed_audit as SA

SEEDS = {t: int(t[1:]) + 400000 for t in F.D10_TIDS}           # D49 fake-executor test seeds (registry row)


@pytest.fixture
def fx(tmp_path):
    """The D49 fixture, laid out as g6_compile would: base/specs, base/plans/seq_<draw>.json, base/compile_summary."""
    raw = tmp_path / "raw"
    doc, _ = F.d10_fixture_trials(raw, SEEDS, 100000, seed_guard="runner_seeds")
    base = tmp_path / "base"
    (base / "specs").mkdir(parents=True)
    (base / "plans").mkdir()
    specs = []
    for t in doc["trials"]:
        s = base / "specs" / t["plan_spec"]
        shutil.copyfile(raw / t["plan_spec"], s)
        shutil.copyfile(raw / t["plan"], base / "plans" / f"seq_{t['draw_seed']}.json")
        specs.append(s)
    shutil.copyfile(raw / "compile_summary.json", base / "compile_summary.json")
    return {"base": base, "specs": specs, "doc": doc}


def _build(fx, **kw):
    kw.setdefault("seed_check", "none")
    kw.setdefault("fixture", True)                     # the D49 fixture plans lack g6_compile provenance (D53-L4)
    return TL.build(fx["specs"], fx["base"] / "compile_summary.json", fx["base"] / "plans", fx["base"], **kw)


def test_builds_the_fixture_list_and_the_runner_accepts_it(fx):
    doc, rep = _build(fx)
    assert [t["seed"] for t in doc["trials"]] == list(SEEDS.values())
    for t, f in zip(doc["trials"], fx["doc"]["trials"]):
        assert set(t) == set(RN.TRIAL_FIELDS)
        for k in ("seed", "draw_rule", "draw_seed", "r", "scramble", "solution", "plan_spec_sha256", "plan_sha256"):
            assert t[k] == f[k], k
        assert t["hold"] == RN.DECLARED_HOLD and t["scored"] is False
        assert t["plan"] == f"plans/seq_{t['draw_seed']}.json" and t["plan_spec"].startswith("specs/")
    cfg = doc["config"]
    assert (cfg["compute_cap_h"], cfg["per_solve_wall_cap_h"], cfg["min_free_mem_gb"], cfg["workers"],
            cfg["seed_guard"], cfg["retry_max_tour"]) == (60.0, 19.0, 6.0, 1, "runner_seeds", 3)
    assert doc["skipped_draws"] == [] and doc["compile_summaries"][0]["path"] == "compile_summary.json"
    X.load_g6_trials(json.loads(json.dumps(doc)), base=fx["base"])             # the runner's full check again
    assert rep["registered_list_sha256"] == GI.registered_list_sha256(json.loads(json.dumps(doc)))
    assert any("no spec_sha256 provenance" in w for w in rep["warnings"])      # fixture plans: not g6_compile files
    assert rep["fixture"] is True


def test_cli_writes_list_and_registration_once(fx, tmp_path, monkeypatch):
    orig = TL.build
    monkeypatch.setattr(TL, "build", lambda *a, **k: orig(*a, **{**k, "seed_check": "none", "fixture": True}))
    out = fx["base"] / "trials.json"
    args = ["--base", str(fx["base"]), "--specs", ",".join(map(str, fx["specs"])), "--summary",
            str(fx["base"] / "compile_summary.json"), "--plans", str(fx["base"] / "plans"), "--out", str(out)]
    assert TL.main(args) == 0
    reg = json.loads((fx["base"] / "trials_registration.json").read_text())
    assert reg["trials_file_sha256"] == C.sha256_file(out) and reg["fixture"] is True
    assert reg["registered_list_sha256"] == GI.registered_list_sha256(json.loads(out.read_text()))
    assert TL.main(args) == 2                                                    # never overwritten


def _mutate_plan(fx, i, fn):
    t = fx["doc"]["trials"][i]
    p = fx["base"] / "plans" / f"seq_{t['draw_seed']}.json"
    plan = json.loads(p.read_text())
    fn(plan)
    p.write_text(json.dumps(plan))


@pytest.mark.parametrize("what,needle", [
    ("missing_plan", "missing in"),
    ("failed_plan", "compiled plan failed"),
    ("other_solution", "meta.moves != the spec's solution"),
    ("other_spec", "compiled from another spec"),
    ("summary_fail", "records a failure"),
    ("gate_failed", "failed the G6 gate"),
    ("outside_base", "is not under --base"),
])
def test_refusals(fx, tmp_path, what, needle):
    t0 = fx["doc"]["trials"][0]
    sp = fx["base"] / "compile_summary.json"
    if what == "missing_plan":
        (fx["base"] / "plans" / f"seq_{t0['draw_seed']}.json").unlink()
    elif what == "failed_plan":
        _mutate_plan(fx, 0, lambda p: p.update(fail={"kind": "ik"}))
    elif what == "other_solution":
        _mutate_plan(fx, 0, lambda p: p["meta"].update(moves="R"))
    elif what == "other_spec":
        _mutate_plan(fx, 0, lambda p: p["g6"].update(spec_sha256="0" * 64))
    elif what in ("summary_fail", "gate_failed"):
        s = json.loads(sp.read_text())
        if what == "summary_fail":
            s["records"][0]["fail"] = {"kind": "ik"}
        else:
            s["g6_gates_failed"] = [str(t0["draw_seed"])]
        sp.write_text(json.dumps(s))
    elif what == "outside_base":
        moved = tmp_path / "elsewhere.json"
        shutil.copyfile(fx["specs"][0], moved)
        fx["specs"][0] = moved
    with pytest.raises(TL.BuildError) as e:
        _build(fx)
    assert any(needle in p for p in e.value.args[0]), e.value.args[0]


def test_the_runner_check_is_part_of_the_build(fx):
    """A spec edited after its plan was compiled: provenance has no spec hash (fixture), so the runner's own
    re-verification must catch it (scramble recomputed from the draw rule)."""
    s = json.loads(fx["specs"][0].read_text())
    s["g6"]["scramble"]["cubie"] = {"cp": list(range(8)), "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12}
    fx["specs"][0].write_text(json.dumps(s))
    with pytest.raises(TL.BuildError) as e:
        _build(fx)
    assert "runner's own check refuses" in e.value.args[0][0]


def test_dev_block_seed_check(monkeypatch):
    """L5 since the review of 2026-12-24: the table says who holds a seed (with a decision number); the approval is the decision-log row."""
    assert TL.PREP_SEEDS == (52000, 52001, 52002, 52003, 52100, 52101, 52102) and TL.registry_problems(list(TL.PREP_SEEDS)) == []
    assert "outside the development sub-block" in TL.registry_problems([38000])[0]
    for s in (52004, 52099, 52103, 52199, 52200, 52999):                    # exactly the seeds of the draft, no neighbour, no registered seed
        assert "preparation seed" in TL.registry_problems([s])[0], s
    base = tuple(e for e in SA.REGISTRY if not (e.space == "seed" and e.lo <= 52000 <= e.hi))
    assert "holds it for G6" in _with(monkeypatch, base)[0]
    for status, src, ok in (("reserved", "D53 T-5", False), ("approved-unused", "G-7 (no id)", False),
                            ("approved-unused", "G6_DECISIONS_SHEET.md G-7; P-999", True), ("used", "P-998", True)):
        got = _with(monkeypatch, base + (SA.Entry(52000, 52099, "seed", status, "G6 development sub-block (test)", src),))
        assert (got == []) is ok, (status, src)


def _with(monkeypatch, registry):
    monkeypatch.setattr(SA, "REGISTRY", registry)
    return TL.registry_problems([52000, 52002])


def _log(*rows):
    return [("test", "\n".join(rows) + "\n")]


GOOD = "| P-950 | **G6: preparation seeds 52000, 52001, 52002 approved for S1 part 2** | **APPROVED (USER DECISION 2027-01-01)** |"


def test_the_seeds_need_a_named_row_that_approves_exactly_them():
    ask = lambda pid, *rows, seeds=(52002, 52000, 52001): TL.seed_decision_problems(list(seeds), pid, _log(*rows))  # noqa: E731
    assert ask("P-950", GOOD) == []
    assert "'reserved' in the seed table is no approval" in ask(None, GOOD)[0]                # held, but nobody approved a run
    assert "not a row of the committed" in ask("P-951", GOOD)[0] and "not a decision-log id" in ask("950", GOOD)[0]
    for bad in (GOOD.replace("52001, ", ""), GOOD.replace("52002 approved", "52002, 52003 approved"), GOOD.replace("52000, 52001, 52002", "52000-52002"),
                GOOD.replace("approved for", "proposed for").replace("APPROVED", "OPEN"), GOOD.replace("APPROVED", "REFUSED"), GOOD.replace("G6", "G4")):
        assert ask("P-950", bad), bad
    assert ask("P-950", GOOD, seeds=(52000, 52001)) and ask("P-950", GOOD, seeds=(52000, 52001, 52002, 52003))


def test_the_builder_asks_for_the_row(fx, monkeypatch):
    """The fixture's seeds stand in for the preparation seeds."""
    seeds = sorted(SEEDS.values())
    monkeypatch.setattr(TL, "PREP_SEEDS", tuple(seeds))
    monkeypatch.setattr(SA, "REGISTRY", tuple(SA.REGISTRY) + (SA.Entry(seeds[0], seeds[-1], "seed", "reserved", "test", "P-999", block=TL.PILOT_BLOCK),))
    with pytest.raises(TL.BuildError) as e:
        _build(fx, seed_check="dev_block")
    assert len(e.value.args[0]) == 1 and "no --seed-decision" in e.value.args[0][0]
    row = f"| P-950 | **G6: preparation seeds {', '.join(map(str, seeds))} approved** | **APPROVED (USER DECISION 2027-01-01)** |"
    doc, rep = _build(fx, seed_check="dev_block", seed_decision="P-950", log_texts=_log(row))
    assert rep["seed_decision"] == "P-950" and sorted(t["seed"] for t in doc["trials"]) == seeds


def test_fixture_seeds_are_refused_by_the_default_seed_check(fx):
    with pytest.raises(TL.BuildError) as e:
        _build(fx, seed_check="dev_block")
    assert all("outside the development sub-block" in p for p in e.value.args[0])


@pytest.mark.parametrize("row,more,needle", [
    ("| P-950 | **G6: preparation seeds 52000, 52001, 52002**, to be approved by the user | **OPEN** |", (), "not an approval"),
    (GOOD.replace("52002 approved", "52002 and 52003 approved"), (), "also names [52003]"),
    (GOOD.replace("approved for S1", "approved; S1 uses 52100 too"), (), "also names [52100]"),
    (GOOD, ("| P-950 | **G6: preparation seeds 52000, 52001, 52002** | **REFUSED** |",), "2 rows with the number"),
    (GOOD, (GOOD,), "2 rows with the number"),                              # the same row twice is refused as well
    (GOOD.replace("APPROVED (USER DECISION 2027-01-01)", "RECORDED"), (), "its last cell is"),
    (GOOD.replace("approved for", "approved, pending the freeze, for"), (), "not an approval")])
def test_loose_rows_are_refused(row, more, needle):
    """Closing check of 2026-12-24."""
    assert any(needle in p for p in TL.seed_decision_problems([52000, 52001, 52002], "P-950", _log(row, *more)))


def test_the_real_start_reads_its_approval_as_strictly():
    import d53_testutil as U
    sha = "a" * 64
    ask = lambda *rows: C.approval_problems(_log(*rows), "P-950", must_quote=(sha,))[0]  # noqa: E731
    row = f"| P-950 | **G6 run approved; registered list {sha}** | **APPROVED (USER DECISION 2027-01-01)** |"
    assert ask(row) == [] == ask(U.approval_row("P-950", sha))
    for bad in ((row, row), (row, row.replace("APPROVED (", "REFUSED (")), (row.replace("run approved", "run to be approved"),),
                (row.replace("APPROVED (USER DECISION 2027-01-01)", "OPEN"),), (row.replace("APPROVED (USER DECISION 2027-01-01)", "RECORDED"),)):
        assert ask(*bad), bad


def test_the_machine_check_seed_has_its_own_words_and_the_log_can_be_switched_off(fx, monkeypatch):
    assert TL.MACHINE_CHECK_SEEDS == (52010,) and not set(TL.MACHINE_CHECK_SEEDS) & set(TL.PREP_SEEDS)
    assert TL.registry_problems([52010], TL.MACHINE_CHECK_SEEDS) == [] and TL.registry_problems([52010]) and TL.registry_problems([52000], TL.MACHINE_CHECK_SEEDS)
    row = "| P-951 | **G6: machine-check seeds 52010 approved** | **APPROVED (USER DECISION 2027-01-01)** |"
    ask = lambda r, w: TL.seed_decision_problems([52010], "P-951", _log(r), w)  # noqa: E731
    assert ask(row, TL.MACHINE_WORDS) == [] and ask(row, TL.SEED_WORDS) and ask(row.replace("machine-check", "preparation"), TL.MACHINE_WORDS)
    seeds = sorted(SEEDS.values())
    monkeypatch.setattr(TL, "MACHINE_CHECK_SEEDS", tuple(seeds))
    monkeypatch.setattr(SA, "REGISTRY", tuple(SA.REGISTRY) + (SA.Entry(seeds[0], seeds[-1], "seed", "reserved", "test", "P-999", block=TL.PILOT_BLOCK),))
    kw = dict(seed_check="dev_block", seed_decision="P-951", log_texts=_log(row.replace("52010", ", ".join(map(str, seeds)))), machine_check=True)
    shas = []
    for exp, over in (("M_log", None), ("M_nolog", {"pose_log": False}), ("M_pause", None)):    # the same solve three times, three lists
        doc, rep = _build(fx, exp=exp, config_over=over, **kw)
        assert doc["config"]["pose_log"] is (over is None) and rep["machine_check"] and rep["pose_log"] is (over is None)
        shas.append(rep["registered_list_sha256"])
    assert len(set(shas)) == 3
    with pytest.raises(TL.BuildError):
        _build(fx, **{**kw, "machine_check": False})                        # not without the flag


def test_the_command_hands_both_options_on(fx, monkeypatch):
    got = {}
    monkeypatch.setattr(TL, "build", lambda *a, **k: got.update(k) or (_ for _ in ()).throw(TL.BuildError(["seen"])))
    base = ["--base", str(fx["base"]), "--specs", "x", "--summary", "s", "--plans", "p", "--out", str(fx["base"] / "t.json"), "--seed-decision", "P-951"]
    assert TL.main([*base, "--machine-check", "--no-pose-log"]) == 2 and got["machine_check"] and got["config_over"] == {"pose_log": False}
    assert TL.main(base) == 2 and not got["machine_check"] and got["config_over"] is None and got["seed_decision"] == "P-951"


# ---- the user's own yes (last check of 2026-12-24, L4; item 6) ----------------------------------------------------------------------------------
@pytest.mark.parametrize("last", ["APPROVED", "APPROVED 2027-01-01", "APPROVED (USER STANDING APPROVAL, P-214)", "APPROVED (USER DECISION 2027-01-01) (conditional)",
                                  "APPROVED IN PRINCIPLE (USER DECISION 2027-01-01)", "APPROVED unless PR3 fails", "APPROVED, then stopped by the user"])
def test_only_the_users_own_yes_lets_something_run(last):
    good = "APPROVED (USER DECISION 2027-01-01)"
    assert TL.seed_decision_problems([52000, 52001, 52002], "P-950", _log(GOOD)) == []
    assert any("user's own yes" in p for p in TL.seed_decision_problems([52000, 52001, 52002], "P-950", _log(GOOD.replace(good, last))))


def test_a_row_without_a_status_cell_or_with_a_condition_in_its_text_is_refused():
    ask = lambda r: TL.seed_decision_problems([52000, 52001, 52002], "P-950", _log(r))  # noqa: E731
    assert ask("| P-950 | **G6: preparation seeds 52000, 52001, 52002 approved by the user** |")
    for words in ("in principle", "unless PR3 fails", "conditional on G4", "under the standing approval"):
        assert any("not an approval" in p for p in ask(GOOD.replace("approved for S1", f"approved {words} for S1"))), words


@pytest.mark.parametrize("item", ["G-32", "G-9"])
def test_the_two_planning_rows_pass_under_the_standing_approval_and_open_no_run(item):
    """The very rows of V31_CODE_STATUS.md, and the example of a row for a run."""
    import re
    text = (C.D49 / "V31_CODE_STATUS.md").read_text(encoding="utf-8")
    (row,) = re.findall(rf"^- {item}: `(\| P-NNN \|.*\|)`$", text, flags=re.M)
    row = row.replace("P-NNN", "P-950")
    assert "STANDING APPROVAL, P-214" in row and C.planned_decision_problems(_log(row), "P-950", item) == []
    assert C.planned_decision_problems(_log(row), "P-950", "G-33") and C.planned_decision_problems(_log(row, row), "P-950", item)
    assert C.approval_problems(_log(row), "P-950")[0]                         # the same row lets nothing run
    assert C.planned_decision_problems(_log(row.replace("APPROVED (", "PROPOSED (")), "P-950", item)
    (run,) = re.findall(r"^- a run: `(\| P-NNN \|.*\|)`$", text, flags=re.M)
    run = run.replace("P-NNN", "P-951").replace("SHA-256-OF-THE-LIST", "a" * 64).replace("yyyy-mm-dd", "2027-01-01")
    assert C.approval_problems(_log(run), "P-951", must_quote=("a" * 64,))[0] == []
    (seeds,) = re.findall(r"^- the seeds of a preparation list: `(\| P-NNN \|.*\|)`$", text, flags=re.M)
    assert TL.seed_decision_problems([52000, 52001, 52002], "P-952", _log(seeds.replace("P-NNN", "P-952").replace("yyyy-mm-dd", "2027-01-01"))) == []


# ---- the numbers of draft v3.1 §6.2 and §6.3 ------------------------------------------------------------------------------------------------------
def long_list(tmp_path, **kw):
    """The long plan 880020 (a real plan file) with made-up operations in place of a compiled plan; nothing is compiled."""
    import s0_dryrun as S0
    from g6_pipeline import attach_compile
    src = C.D49 / "s0_dryrun" / "specs" / "spec_880020.json"
    spec = json.loads(src.read_text(encoding="utf-8"))
    (tmp_path / "plans").mkdir()
    shutil.copyfile(src, tmp_path / src.name)
    (tmp_path / "plans" / "seq_880020.json").write_text(json.dumps(attach_compile(spec, S0.fake_compile(spec))))
    (tmp_path / "s.json").write_text(json.dumps({"meta": {"seeds": [880020], "specs": [], "planner_data_sha256": dict(TL.GI.GD.PLANNER_DATA)}, "records": [{"j": 0, "moves": spec["g6"]["solution"], "fail": None}],
                                                 "g6_gates_failed": []}))
    return TL.build([tmp_path / src.name], tmp_path / "s.json", tmp_path / "plans", tmp_path, seed_check="none", fixture=True, **kw)


def test_a_long_solve_fits_the_numbers_of_the_draft_and_not_the_old_ones(tmp_path):
    doc, rep = long_list(tmp_path)
    busy = rep["totals"]["wall_h"]["busy"]
    assert doc["config"]["per_solve_wall_cap_h"] == 37.0 and doc["config"]["compute_cap_h"] == 60.0 and doc["config"]["min_free_mem_gb"] == 6.0
    assert 9.0 < busy < 12.2                                                # the draft plans with 12.2 h for the slow machine
    shutil.rmtree(tmp_path / "plans")
    for over, needle in (({"per_solve_wall_cap_h": 8.0}, "per_solve_wall_cap_h 8"), ({"compute_cap_h": 9.0}, "compute_cap_h 9")):
        with pytest.raises(TL.BuildError) as e:
            long_list(tmp_path, config_over=over)
        assert needle in str(e.value.args[0]), e.value.args[0]
        shutil.rmtree(tmp_path / "plans")


def test_each_step_has_its_own_cap_and_mark():
    s, l = {"random_moves"}, {"uniform_state"}
    assert TL.config_for([52000, 52001, 52002], s) == ({"compute_cap_h": 60.0, "per_solve_wall_cap_h": 19.0}, [])
    assert TL.config_for([52003], l) == ({"compute_cap_h": 60.0, "per_solve_wall_cap_h": 37.0}, [])
    assert TL.config_for([52100, 52101, 52102], s) == ({"compute_cap_h": 20.0, "per_solve_wall_cap_h": 19.0}, [])
    assert TL.config_for([52010], s, True)[0]["compute_cap_h"] == TL.MACHINE_CAP_H
    assert "different steps" in TL.config_for([52002, 52100], s)[1][0] and "list of its own" in TL.config_for([52002, 52003], s | l)[1][0]
    v3 = (C.D49 / "PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md").read_text(encoding="utf-8")
    assert "S1 part 2 and L together 60 h" in v3 and "**P: 20 h.**" in v3 and "(19 h short, 37 h long)" in v3 and "at least 6 GB available" in v3


def test_the_caps_of_the_draft_hold_the_estimates_of_the_runner_and_refuse_more(fx, monkeypatch):
    import g6_camera_start as CS
    short, long = (RN.estimate_solve(CS.PLANNING_COUNTS[k])["wall_h"]["busy"] for k in ("random_moves", "uniform_state"))
    assert 3 * short < 20 < 4 * short and 5 * short + long < 60                # P: three solves fit, a fourth does not; S1 part 2 with two repeats and L
    assert max(short, 6.2) < 19 and max(long, 12.2) < 37
    monkeypatch.setattr(TL, "CAPS_H", {tuple(SEEDS.values()): 1.0})            # the same check in the builder: a list above its cap is not written
    with pytest.raises(TL.BuildError) as e:
        _build(fx)
    assert "compute_cap_h 1.0" in str(e.value.args[0])
