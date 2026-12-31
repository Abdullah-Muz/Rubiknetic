"""Contract test: the G6 adapter's field mapping (g6_exec.run_job + g6_adapter_contract) over the six committed D10
records (READ-ONLY; their bytes are checked unchanged). FAKE executor only (replays the D10 executor fields; no
simulation, compile or rendering); the frozen seq_tour.py / run.py are read as text (ast), never imported. Does not
read any pilot_r2 file. UNSCORED."""
from __future__ import annotations

import ast
import hashlib
import json

import pytest

import d49_readonly as RO
import g6_adapter_contract as AC
import g6_exec as X
import g6_fake_executor as F
import g6_rescore as RS
import g6_verdict as V
from rubiknetic.g6 import record_order as RORD

ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
SIX = {t: int(t[1:]) for t in F.D10_TIDS}
SEQ_TOUR = RO.REPO / "experiments" / "D28_g4_planner" / "seq_tour.py"
G4_RUN = RO.REPO / "experiments" / "E9_scored_g4" / "run.py"


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def mapped(tmp_path_factory):
    before = {t: _sha(F.R4_RECORDS / f"{F.TOUR_OF[t]}.json") for t in F.D10_TIDS}
    d10 = {t: F.fixture_record(t) for t in F.D10_TIDS}                         # tours of today's robot under the old names
    d = tmp_path_factory.mktemp("ac6")
    doc, src = F.d10_fixture_trials(d, SIX, 500000)
    doc2, info = X.load_g6_trials(doc, base=d)
    out = d / "run"
    n = X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(src), code=CODE,
                  log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
                  find_workers=lambda o: [], load_retry_sleep_s=0.0)
    assert n == 6
    g6 = {t["tid"]: (src[t["tid"]], json.loads((out / t["exp"] / f"{t['tid']}.json").read_text(encoding="utf-8")))
          for t in doc["trials"]}
    rep = AC.contract_report(d10, g6)
    assert {t: _sha(F.R4_RECORDS / f"{F.TOUR_OF[t]}.json") for t in F.D10_TIDS} == before      # read-only
    return d10, g6, rep


def plan_of(r):
    t = V.JudgedTrial(draw_seed=r["g6"]["draw_seed"])
    t.aim_angles = RO.aim_check().expected_of_file(F.R4_PLANS / f"seq_{r['plan_meta']['seed']}.json")
    return t


def test_every_field_is_classified(mapped):
    _d10, _g6, rep = mapped
    assert rep["unclassified_fields"] == [] and rep["n_records"] == 6


def test_the_old_records_of_d10_lack_what_came_later():
    """FACT over the six D10 records: every executor field the G6 checks read is present except carry_logs (before D42), aim and turn_places
    (before round 4); mem_wait is the only runner field absent (written at e3fa63b without it)."""
    rep = AC.contract_report({t: json.loads((F.D10_RECORDS / f"{t}.json").read_text(encoding="utf-8")) for t in F.D10_TIDS})
    later = ["aim", "carry_logs", "turn_places"]
    assert rep["unclassified_fields"] == [] and rep["by_status"]["derivable"] == sorted(f for f, _ in AC.EXECUTOR_FIELDS if f not in later)
    assert rep["by_status"]["missing"] == rep["needed_but_not_derivable_from_executor"] == later and "partial" not in rep["by_status"]
    assert rep["fields"]["carry_logs"]["reason"].startswith("D10 ran at e3fa63b")
    assert rep["by_status"]["runner_writes (absent in the committed records)"] == ["mem_wait"]


def test_every_field_is_derivable_from_todays_robot(mapped):
    _d10, _g6, rep = mapped
    assert rep["by_status"]["derivable"] == sorted(f for f, _ in AC.EXECUTOR_FIELDS)
    assert "missing" not in rep["by_status"] and "partial" not in rep["by_status"] and rep["needed_but_not_derivable_from_executor"] == []
    assert not any("reason" in row for row in rep["fields"].values())
    assert len(rep["by_status"]["runner_writes"]) == len(AC.RUNNER_FIELDS) + len(AC.FILES_FIELDS)
    assert rep["by_status"]["legacy_read_only"] == ["aborted", "harness_error"]
    assert all(rep["fields"][f]["present_in"] == 0 for f in AC.NOT_IN_EXECUTOR_RECORDS)
    assert rep["by_status"]["derivable_from_executor_record"] == [
        "g6.execution_order", "g6.over_per_solve_wall_cap", "g6.retry_budget"]
    assert len(rep["by_status"]["runner_supplied_from_plan_spec"]) == 14


def test_adapter_mapping_writes_every_g6_field_and_keeps_executor_values(mapped):
    """run_job (the adapter boundary) applied to each executor part: every G6 record field the contract lists is
    present, and no executor value is changed (seed / hold / plan are the fixture trial's, set by the fake)."""
    d10, g6, rep = mapped
    for tid, row in rep["g6_records"].items():
        assert row == {"missing_in_g6_record": [], "executor_values_changed": []}, tid
    for tid, (src, r) in g6.items():
        assert r["g6"]["execution_order"] == RORD.execution_order(d10[src]), tid   # the record's order = executor order
        assert r["g6"]["retry_budget"] == {"config": 3, "record": d10[src]["online_rules"]["retry_max_tour"]}
        assert all(r[f] == d10[src][f] for f in ("carry_logs", "aim", "turn_places"))


def test_contract_lists_every_field_the_scorers_read(mapped, monkeypatch):
    """Completeness: run both scorers over the six adapted records with an access-recording dict; every top-level and
    g6-block field they read is in the contract table."""
    d10, _g6, _rep = mapped
    seen, seen_g6 = set(), set()

    class T(dict):
        box = seen

        def __getitem__(self, k):
            self.box.add(k)
            return dict.__getitem__(self, k)

        def get(self, k, d=None):
            self.box.add(k)
            return dict.get(self, k, d)

        def __contains__(self, k):
            self.box.add(k)
            return dict.__contains__(self, k)

    class TG(T):
        box = seen_g6

    def wrap(r):
        r = r if isinstance(r, T) else T(r)
        g = dict.get(r, "g6")
        if isinstance(g, dict) and not isinstance(g, TG):
            dict.__setitem__(r, "g6", TG(g))
        return r

    real = RORD.ordered_view
    monkeypatch.setattr(RORD, "ordered_view", lambda rec: (lambda v, p: (wrap(v) if isinstance(v, dict) else v, p))(
        *real(rec)))
    for t in F.D10_TIDS:
        r = wrap(V.adapt_g4_record(d10[t]))
        V.evaluate_solve(r, plan_of(r))
        RS.score_record(r)
    known = set(AC.all_fields()) | {AC.CAMERA_FIELD}
    assert seen - known == set(), sorted(seen - known)
    assert seen_g6 - {f for f, _s, _n in AC.G6_BLOCK_FIELDS} == set(), sorted(seen_g6)


def _func(path, name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


def test_real_adapter_calls_the_frozen_entry_point_with_its_signature():
    """SeqTourG6Executor.run_tour calls seq_tour.scored_tour with exactly the frozen signature's keywords (static
    parse; seq_tour is not imported), as the G4 runner's SeqTourExecutor does."""
    sig = [a.arg for a in _func(SEQ_TOUR, "scored_tour").args.args]
    assert sig == ["seed", "hold", "plan_path", "fault", "fault_op", "scored_seeds"]
    calls = [n for n in ast.walk(_func(RO.HERE / "g6_exec.py", "run_tour")) if isinstance(n, ast.Call)
             and getattr(n.func, "attr", None) == "scored_tour"]
    assert len(calls) == 1 and [k.arg for k in calls[0].keywords] == sig
    g4 = [n for n in ast.walk(_func(G4_RUN, "run_tour")) if isinstance(n, ast.Call)
          and getattr(n.func, "attr", None) == "scored_tour"]
    assert [k.arg for k in g4[0].keywords] == sig
    # the G6 runner metadata keeps the G4 names (only "runner" differs)
    g4_meta = {k.value for k in next(n for n in ast.walk(_func(G4_RUN, "metadata")) if isinstance(n, ast.Dict)).keys}
    assert g4_meta == {f for f, _ in AC.RUNNER_FIELDS[:12]}
    g6_meta = {k.value for k in next(n for n in ast.walk(_func(RO.HERE / "g6_exec.py", "metadata"))
                                     if isinstance(n, ast.Dict)).keys}
    assert g6_meta == g4_meta


def test_executor_field_table_matches_seq_tour_source():
    """Every executor field in the table is a key seq_tour.run writes (string constant used as a record key in
    seq_tour.py), so the table cannot list a field the frozen executor never emits."""
    src = SEQ_TOUR.read_text(encoding="utf-8")
    for f, _ in AC.EXECUTOR_FIELDS:
        assert f'"{f}"' in src, f
    for f in ("harness_error",):                                   # main() only, not the scored path
        assert f'"{f}"' in src
    assert '"aborted"' not in src


def test_committed_report_is_the_regenerated_one(mapped):
    """results/adapter_contract_r4_2026-12-31.json = g6_adapter_contract.py's CLI output (contract_report over the six fixture tours, without
    the G6 records). The report of 2026-12-19 over the records of D10 stays as it was made; the table has grown since."""
    d10, _g6, _rep = mapped
    committed = json.loads((RO.HERE / "results" / "adapter_contract_r4_2026-12-31.json").read_text(encoding="utf-8"))
    assert committed == json.loads(json.dumps(AC.contract_report(d10)))
