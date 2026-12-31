"""Probes for REVIEW_DRAFT_v1_INDEPENDENT.md (UNSCORED; fake executor only; no simulation; no pilot_r2 file read).

Each probe asserts the behaviour the pre-registration draft v1 promises or a reviewer would expect. A probe was marked
``xfail(strict=True)`` with the finding id while the code did not behave that way; every finding here is now fixed
(IR-4 by decision G-28 / G-26 option (c), P-202, 2026-12-19) and each probe is an ordinary test.
Run: pytest -q -p no:cacheprovider -o addopts="" experiments/D49_g6_offline/probes
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

D49 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D49))

import d49_relog_testsupport as RELOG  # noqa: E402
import g6_combined as GC  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_pipeline as PIPE  # noqa: E402
import g6_verdict as V  # noqa: E402

from rubiknetic.cube_logic import SOLVED, parse  # noqa: E402
from rubiknetic.g6.cube import cubie_record  # noqa: E402

R4 = X.R4
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
TWO = {"s28145": 28145, "s28147": 28147}            # s28145 replays a passing tour, s28147 a SAFE_STOP


def _git(*a):
    return ""


def _run(out, d, doc, **kw):
    doc2, info = X.load_g6_trials(doc, base=d)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(kw.pop("src")),
                     code=CODE, log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
                     find_workers=lambda o: [], load_retry_sleep_s=0.0, **kw)


def _verdict(out, d, doc, **kw):
    return X.run_verdict(out, trials=doc, plan_root=d, code=CODE, git=_git, **kw)


@pytest.fixture(scope="module")
def clean(tmp_path_factory):
    d = tmp_path_factory.mktemp("rv1")
    doc, src = F.d10_fixture_trials(d / "plans", TWO, 500000)
    out = d / "run"
    _run(out, d / "plans", doc, src=src)
    return d / "plans", doc, src, out


# Added by the author (2026-12-31, second reading, finding 2): ``adapted`` is a real record of round D10, flown before arm A aimed (P-277). G4 judges that round
# without the aiming, by its name; G6 never exempts a record by the name it carries, so the two cases that ask about this old record (IR-6, IR-11) say the round
# themselves. What they assert is unchanged. The other cases replay tours of today's robot and need nothing.
OLD = {"flown_as": "D10"}


@pytest.fixture(scope="module")
def adapted():
    rec = json.loads((F.D10_RECORDS / "s28145.json").read_text(encoding="utf-8"))
    return V.adapt_g4_record(rec)


# ---------------------------------------------------------------------------------------------------------- IR-2
# FIXED (review IR-2): attempt registry + registered-list SHA-256 (g6_integrity.attempt_report / pin_problems); ordinary
# test now
def test_ir2_second_attempt_folder_is_not_detected(clean, tmp_path):
    plans, doc, src, out = clean
    out2 = tmp_path / "run_attempt2"
    _run(out2, plans, doc, src=src)
    v1, v2 = _verdict(out, plans, doc), _verdict(out2, plans, doc)
    assert v1["aggregate"]["status"] == "REPORTED"
    # expected: the verdict (or the runner) knows about earlier attempts over the registered block
    assert v2["aggregate"]["status"] != "REPORTED" or any("attempt" in str(p) for p in v2["integrity_problems"])


# ---------------------------------------------------------------------------------------------------------- IR-3
# FIXED (review IR-3): aggregate and re-scorer give k/N per stage (per_stage); ordinary test now
def test_ir3_verdict_reports_per_stage(clean):
    plans, doc, src, out = clean
    agg = _verdict(out, plans, doc)["aggregate"]
    assert "per_stage" in agg or "stages" in agg


# ---------------------------------------------------------------------------------------------------------- IR-4
# FIXED by decision G-28 / G-26 option (c) (P-202, 2026-12-19): a cube-state discontinuity (e.g. an unobserved layer
# slip) fails that solve and flags the run for review; it no longer voids the run (H3_DISCONTINUITY_RULE =
# "fail_solve_and_flag"). The geometric-path case of recolouring is reported as the same event (STATE_DISCONTINUITY),
# not as PATHS_DISAGREE. Only positive audit evidence voids a run. Ordinary test now; both scorers agree.
def test_ir4_unobserved_slip_fails_the_solve_not_the_run(clean, tmp_path):
    plans, doc, src, out = clean
    shutil.copytree(out, tmp_path / "run")
    out = tmp_path / "run"
    shutil.copytree(plans, tmp_path / "plans")                      # REVIEW2 C1: a private registry for the re-log
    plans = tmp_path / "plans"
    tid = doc["trials"][0]["tid"]                                   # the passing s28145 replay
    p = out / "G6fake" / f"{tid}.json"
    rec = json.loads(p.read_text())
    obs = [((tl.get("move") or {}).get("observed_move")) for tl in rec["turn_logs"].values()]
    rec["final_observed_state"] = cubie_record(SOLVED.apply_all(parse(" ".join(obs) + " U")))  # slip after the tour
    data = json.dumps(rec).encode()                                 # keep key order (see IR-11)
    os.chmod(p, 0o644)
    p.write_bytes(data)
    lp = out / R4.LEDGER
    lines = R4.read_lines(lp)
    for x in lines:
        if x["tid"] == tid:
            x["sha256"] = R4._sha(data)
    os.chmod(lp, 0o644)
    lp.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))
    RELOG.relog(out, GI.registry_path(plans))   # REVIEW2 C1: TEST SUPPORT, d49_relog_testsupport
    assert GI.H3_DISCONTINUITY_RULE == "fail_solve_and_flag"
    st, probs, _m, _r = GI.integrity(out, registered=doc, plan_root=plans, code=CODE, git=_git)
    assert st is None and probs == [], probs                        # the run is scored (no run-level cause)
    v = _verdict(out, plans, doc)
    assert v["trials"][tid]["pass"] is False                        # ... the slipped solve fails
    assert "5.4 final-state" in v["trials"][tid]["failure_ids"]
    sd = v["state_discontinuities"]
    assert [r["tid"] for r in sd["trials"]] == [tid] and sd["flag_for_review"] is True
    assert "flagged for review" in sd["statement"] and "positive audit evidence" in sd["statement"]
    cb = V.colour_block(rec)
    assert cb["status"] == "STATE_DISCONTINUITY" and cb["geometric_matches_final"] is False   # one event, not two
    agg = v["aggregate"]
    assert agg["status"] == "REPORTED" and agg["k_success"] == 0 and agg["n_started"] == 2
    c = GC.combined_verdict(out, doc, plans, code=CODE, git=_git)   # both scorers agree on all of it
    assert c["comparison"]["agree"] and c["combined_status"] == "REPORTED", c["comparison"]["disagreements"]
    assert c["rescore"]["state_discontinuities"] == [tid] and c["flagged_for_review"] is True
    assert "state_discontinuities" in c["comparison"]["compared"]


# ---------------------------------------------------------------------------------------------------------- IR-6
# FIXED (review IR-6): g6_verdict recomputes the scramble state with PIPE.scramble_cubie (no solver); ordinary test now
def test_ir6_verdict_does_not_depend_on_a_wall_clock_solver(adapted, monkeypatch):
    assert V.evaluate_solve(adapted, **OLD)["pass"] is True

    def timeout(*a, **k):
        raise RuntimeError("could not derive a move sequence (solver time-out on a busy verdict host)")

    monkeypatch.setattr(PIPE, "make_scramble", timeout)
    assert V.evaluate_solve(copy.deepcopy(adapted), **OLD)["pass"] is True


# ---------------------------------------------------------------------------------------------------------- IR-8
# FIXED (review IR-8): no rate, interval or per-op rate while INCOMPLETE; ordinary test now
def test_ir8_incomplete_run_reports_no_rate(tmp_path):
    d = tmp_path / "plans"
    doc, src = F.d10_fixture_trials(d, TWO, 500000)
    out = tmp_path / "run"
    with pytest.raises(X.Interrupted):
        _run(out, d, doc, src=src, stop_after=1)                    # trial 2 never begun; the run can resume
    agg = _verdict(out, d, doc)["aggregate"]
    assert agg["status"] == "INCOMPLETE"
    assert "solve_success" not in agg


# ---------------------------------------------------------------------------------------------------------- IR-11
# FIXED (review IR-11): record block d49-g6-record-block-v2 carries g6.execution_order (lists); every reader orders
# phases / phase_end_core_pose / turn_logs / handoff_logs by it (rubiknetic.g6.record_order); ordinary test now. The
# extra assertions show it passes for the right reason: the order comes from the lists, and without them the record
# is rejected instead of being read in key order.
def test_ir11_verdict_is_invariant_to_json_key_order(adapted):
    assert V.evaluate_solve(adapted, **OLD)["pass"] is True
    canon = json.loads(json.dumps(adapted, sort_keys=True))
    assert list(canon["turn_logs"]) != list(adapted["turn_logs"])           # key order really differs (t10 < t2)
    assert GI.h3_problems(("e", "t"), canon) == []
    assert V.evaluate_solve(canon, **OLD)["pass"] is True
    # the order is taken from g6.execution_order: permute its turn list and the same record fails on sequence / state
    bad = copy.deepcopy(canon)
    tl = bad["g6"]["execution_order"]["turn_logs"]
    tl[0], tl[1] = tl[1], tl[0]
    ev = V.evaluate_solve(bad, **OLD)
    assert ev["pass"] is False and any(f.startswith("[5.2 state]") or f.startswith("[5.4") for f in ev["failures"])
    # an old-format record (no order block) is rejected with the reason, never read in key order
    old = copy.deepcopy(adapted)
    del old["g6"]["execution_order"]
    ev = V.evaluate_solve(old, **OLD)
    assert ev["pass"] is False and ev["failures"][0].startswith("[5.1 record-format]") and "IR-11" in ev["failures"][0]
